"""RLPlayer — bridges the Player protocol with the MLP policy network."""

from __future__ import annotations

import random

import torch
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.ticket import Ticket
from tchu.game.card import Card
from tchu.game.route import Route
from tchu.game.sorted_bag import SortedBag
from tchu.game import constants, ch_map

from .state_encoder import (
    encode_state,
    compute_action_mask,
    compute_ticket_data,
    best_ticket_combo,
    ALL_ROUTES,
    ACTION_DIM,
    ACTION_DRAW_DECK,
    ACTION_DRAW_SLOT_BASE,
    ACTION_CLAIM_ROUTE_BASE,
    ACTION_DRAW_TICKETS,
    ACTION_TICKET_KEEP_BASE,
    TICKET_KEEP_SETS,
)
from .model import PolicyValueNet


@dataclass
class RLTransition:
    """A single RL decision step."""

    state: torch.Tensor       # (STATE_DIM,)
    action: int
    log_prob: float
    value: float
    reward: float             # filled in later
    done: bool                # True for last step of the game
    action_mask: torch.Tensor  # (ACTION_DIM,)
    route_ticket_val: float = 0.0  # ticket-relevance of claimed route (0 if not a route claim)


class RLPlayer:
    """Player implementation that uses an MLP policy network.

    Implements the full Player protocol. Each turn creates 1-2 RL decision
    steps (2 for DRAW_CARDS, 1 otherwise).
    """

    def __init__(
        self,
        model: PolicyValueNet,
        device: str = "cpu",
        deterministic: bool = False,
        collect_trajectory: bool = True,
        pbrs_scale: float = 0.1,
        gamma: float = 0.99,
        ticket_explore_prob: float = 0.0,
        ticket_keep_max: int = 1,
        initial_ticket_keep: int = 3,
        epsilon: float = 0.0,
        rng: Optional[random.Random] = None,
        use_synergy_tickets: bool = False,
        ticket_logit_boost: float = 0.0,
    ):
        self.model = model
        self.device = device
        self.deterministic = deterministic
        self.collect_trajectory = collect_trajectory
        self.pbrs_scale = pbrs_scale
        self.gamma = gamma
        self.ticket_explore_prob = ticket_explore_prob
        self.ticket_keep_max = ticket_keep_max
        self.initial_ticket_keep = initial_ticket_keep
        self.epsilon = epsilon
        self.rng = rng or random.Random()
        self.use_synergy_tickets = use_synergy_tickets
        self.ticket_logit_boost = ticket_logit_boost

        # Protocol state
        self.own_id: Optional[PlayerId] = None
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None

        # Cached sub-actions from next_turn()
        self._cached_slot: Optional[int] = None
        self._cached_route: Optional[Route] = None
        self._is_second_draw: bool = False
        self._first_draw_done: bool = False

        # Trajectory collection
        self.trajectory: List[RLTransition] = []

        # PBRS state and cached ticket data
        self._prev_phi: Optional[float] = None
        self._cached_ticket_data: Optional[dict] = None
        self._last_route_count: int = -1  # Track route changes to avoid recomputation

        # Ticket choice storage
        self._initial_tickets: Optional[SortedBag] = None

        # Stats tracking
        self.ticket_draws: int = 0
        self.ticket_explore_draws: int = 0

    def reset(self):
        """Reset for a new game."""
        self.game_state = None
        self.own_state = None
        self._cached_slot = None
        self._cached_route = None
        self._is_second_draw = False
        self._first_draw_done = False
        self.trajectory = []
        self._prev_phi = None
        self._cached_ticket_data = None
        self._last_route_count = -1
        self._initial_tickets = None
        self.ticket_draws = 0
        self.ticket_explore_draws = 0

    # --- Player protocol ---

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self.own_id = own_id
        self.reset()

    def receive_info(self, info: str) -> None:
        pass

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self.game_state = new_state
        self.own_state = own_state

        # Recompute ticket data only when routes change (ticket progress
        # depends only on route connectivity, not card draws)
        if self.own_id is not None and len(own_state.tickets()) > 0:
            opp_pub = new_state.player_state(self.own_id.next())
            route_count = len(own_state.routes) + len(opp_pub.routes)
            if route_count != self._last_route_count:
                self._cached_ticket_data = compute_ticket_data(own_state, new_state, self.own_id)
                self._last_route_count = route_count

                # PBRS: add shaping reward F = gamma * phi(s') - phi(s)
                if (self.collect_trajectory and self.pbrs_scale > 0
                        and self._cached_ticket_data is not None):
                    new_phi = self._cached_ticket_data['phi']
                    if self._prev_phi is not None and len(self.trajectory) > 0:
                        shaping = self.gamma * new_phi - self._prev_phi
                        self.trajectory[-1].reward += shaping * self.pbrs_scale
                    self._prev_phi = new_phi
        elif self._cached_ticket_data is None and self.own_id is not None and len(own_state.tickets()) > 0:
            self._cached_ticket_data = compute_ticket_data(own_state, new_state, self.own_id)

    def set_initial_ticket_choice(self, tickets: SortedBag) -> None:
        self._initial_tickets = tickets

    def choose_initial_tickets(self) -> SortedBag:
        """Keep initial tickets. Strategy controlled by use_synergy_tickets flag."""
        if self._initial_tickets is None or len(self._initial_tickets) <= self.initial_ticket_keep:
            return self._initial_tickets
        if self.use_synergy_tickets:
            chosen = best_ticket_combo(list(self._initial_tickets), self.initial_ticket_keep)
            return SortedBag.from_iterable(chosen)
        # Default: keep lowest-value tickets (least risky)
        sorted_tickets = sorted(
            self._initial_tickets,
            key=lambda t: max(trip.points for trip in t.trips),
        )
        return SortedBag.from_iterable(sorted_tickets[:self.initial_ticket_keep])

    def next_turn(self) -> TurnKind:
        """Main RL decision point — choose from all 95 actions."""
        self._is_second_draw = False
        self._first_draw_done = False
        self._cached_slot = None
        self._cached_route = None

        state_t = encode_state(
            self.game_state, self.own_state, self.own_id, "main",
            ticket_data=self._cached_ticket_data,
        ).to(self.device)
        mask_t = compute_action_mask(
            self.game_state, self.own_state, "main"
        ).to(self.device)

        # Epsilon-greedy ticket exploration: with probability ticket_explore_prob,
        # force draw tickets if available
        explore_tickets = False
        if (self.ticket_explore_prob > 0
                and mask_t[ACTION_DRAW_TICKETS].item() > 0
                and self.rng.random() < self.ticket_explore_prob):
            explore_tickets = True

        action, log_prob, entropy, value = self._select_action(state_t, mask_t)

        if explore_tickets:
            # Override action to draw tickets
            action = ACTION_DRAW_TICKETS
            # Recompute log_prob for the forced action (needed for correct PPO updates)
            with torch.no_grad():
                dist, _ = self.model(state_t.unsqueeze(0), mask_t.unsqueeze(0))
                log_prob = dist.log_prob(torch.tensor([action], device=self.device)).item()
            self.ticket_explore_draws += 1

        # Compute ticket-relevance for route claims
        rtv = 0.0
        if ACTION_CLAIM_ROUTE_BASE <= action < ACTION_DRAW_TICKETS:
            route_idx = action - ACTION_CLAIM_ROUTE_BASE
            if self._cached_ticket_data is not None:
                rtv_list = self._cached_ticket_data.get('route_ticket_value', [])
                if route_idx < len(rtv_list):
                    rtv = rtv_list[route_idx]

        if self.collect_trajectory:
            self.trajectory.append(
                RLTransition(
                    state=state_t.cpu(),
                    action=action,
                    log_prob=log_prob,
                    value=value,
                    reward=0.0,
                    done=False,
                    action_mask=mask_t.cpu(),
                    route_ticket_val=rtv,
                )
            )

        # Decode action
        if action == ACTION_DRAW_DECK:
            self._cached_slot = constants.DECK_SLOT
            return TurnKind.DRAW_CARDS
        elif ACTION_DRAW_SLOT_BASE <= action <= ACTION_DRAW_SLOT_BASE + 4:
            self._cached_slot = action - ACTION_DRAW_SLOT_BASE
            return TurnKind.DRAW_CARDS
        elif ACTION_CLAIM_ROUTE_BASE <= action < ACTION_DRAW_TICKETS:
            route_idx = action - ACTION_CLAIM_ROUTE_BASE
            self._cached_route = ALL_ROUTES[route_idx]
            return TurnKind.CLAIM_ROUTE
        else:  # ACTION_DRAW_TICKETS
            self.ticket_draws += 1
            return TurnKind.DRAW_TICKETS

    def draw_slot(self) -> int:
        """Return the card slot to draw from.

        First call: return cached slot from next_turn().
        Second call: make a new RL decision (second_draw).
        """
        if not self._first_draw_done:
            # First draw — use cached value from next_turn()
            self._first_draw_done = True
            self._is_second_draw = True
            return self._cached_slot

        # Second draw — new RL decision
        self._is_second_draw = False

        state_t = encode_state(
            self.game_state, self.own_state, self.own_id, "second_draw",
            ticket_data=self._cached_ticket_data,
        ).to(self.device)
        mask_t = compute_action_mask(
            self.game_state, self.own_state, "second_draw"
        ).to(self.device)

        action, log_prob, entropy, value = self._select_action(state_t, mask_t)

        if self.collect_trajectory:
            self.trajectory.append(
                RLTransition(
                    state=state_t.cpu(),
                    action=action,
                    log_prob=log_prob,
                    value=value,
                    reward=0.0,
                    done=False,
                    action_mask=mask_t.cpu(),
                )
            )

        # Decode: action 0 = DECK, 1-5 = slots 0-4
        if action == ACTION_DRAW_DECK:
            return constants.DECK_SLOT
        else:
            return action - ACTION_DRAW_SLOT_BASE

    def claimed_route(self) -> Route:
        return self._cached_route

    def initial_claim_cards(self) -> SortedBag:
        """Heuristic: choose card combination with fewest locomotives."""
        options = self.own_state.possible_claim_cards(self._cached_route)
        if not options:
            return SortedBag()
        # Prefer fewest locomotives
        options.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
        return options[0]

    def choose_additional_cards(self, options: List[SortedBag]) -> SortedBag:
        """Heuristic: play additional cards if possible (fewest locos), else give up."""
        if not options:
            return SortedBag()
        options_sorted = sorted(options, key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
        return options_sorted[0]

    def choose_tickets(self, options: SortedBag) -> SortedBag:
        """Use the NN to decide which drawn tickets to keep.

        Encodes state with offered ticket features, masks to ticket-keep
        actions only, and samples from the policy. Falls back to heuristic
        if game_state is not available.
        """
        if len(options) <= 1:
            return options

        # Fallback: if no game state, use heuristic
        if self.game_state is None or self.own_state is None:
            keep = max(1, min(self.ticket_keep_max, len(options)))
            sorted_tickets = sorted(
                options, key=lambda t: max(trip.points for trip in t.trips),
            )
            return SortedBag.from_iterable(sorted_tickets[:keep])

        # Sort offered tickets by value descending (matches encoding order)
        offered_list = sorted(
            list(options),
            key=lambda t: max(trip.points for trip in t.trips),
            reverse=True,
        )

        # Encode state with offered ticket features
        state_t = encode_state(
            self.game_state, self.own_state, self.own_id, "choose_tickets",
            ticket_data=self._cached_ticket_data,
            offered_tickets=offered_list,
        ).to(self.device)
        mask_t = compute_action_mask(
            self.game_state, self.own_state, "choose_tickets",
            n_offered_tickets=len(offered_list),
        ).to(self.device)

        action, log_prob, entropy, value = self._select_action(state_t, mask_t)

        # Record trajectory step for ticket selection decision
        if self.collect_trajectory:
            self.trajectory.append(
                RLTransition(
                    state=state_t.cpu(),
                    action=action,
                    log_prob=log_prob,
                    value=value,
                    reward=0.0,
                    done=False,
                    action_mask=mask_t.cpu(),
                )
            )

        # Decode: which tickets to keep
        keep_idx = action - ACTION_TICKET_KEEP_BASE
        keep_set = TICKET_KEEP_SETS.get(keep_idx, frozenset({0}))
        chosen = [offered_list[i] for i in sorted(keep_set) if i < len(offered_list)]
        if not chosen:
            chosen = [offered_list[0]]
        return SortedBag.from_iterable(chosen)

    # --- RL helpers ---

    def _compute_logit_boost(self, mask: torch.Tensor) -> Optional[torch.Tensor]:
        """Compute ticket-relevance boost for route-claiming logits."""
        if self.ticket_logit_boost <= 0 or self._cached_ticket_data is None:
            return None
        rtv = self._cached_ticket_data.get('route_ticket_value', [])
        if not rtv:
            return None
        boost = torch.zeros(ACTION_DIM, device=self.device)
        for ri in range(min(len(ALL_ROUTES), len(rtv))):
            if rtv[ri] > 0 and mask[ACTION_CLAIM_ROUTE_BASE + ri].item():
                boost[ACTION_CLAIM_ROUTE_BASE + ri] = self.ticket_logit_boost * (rtv[ri] / 15.0)
        return boost

    def _select_action(
        self, state: torch.Tensor, mask: torch.Tensor
    ) -> tuple:
        """Select action using the policy network with epsilon-greedy.

        With probability epsilon, picks a uniformly random valid action
        (Sutton & Barto style exploration). Otherwise uses the policy.

        Returns:
            (action_int, log_prob_float, entropy_float, value_float)
        """
        state_batch = state.unsqueeze(0)
        mask_batch = mask.unsqueeze(0)

        # Epsilon-greedy: with probability epsilon, pick random valid action
        if self.epsilon > 0 and not self.deterministic and self.rng.random() < self.epsilon:
            valid_actions = torch.nonzero(mask > 0, as_tuple=False).squeeze(-1)
            random_idx = self.rng.randint(0, len(valid_actions) - 1)
            action_val = valid_actions[random_idx].item()
            # Still need value estimate and log_prob for the chosen action
            with torch.no_grad():
                dist, value = self.model(state_batch, mask_batch)
                action_t = torch.tensor([action_val], device=self.device)
                log_prob = dist.log_prob(action_t)
                entropy = dist.entropy()
            return (
                action_val,
                log_prob.item(),
                entropy.item(),
                value.item() if value.dim() > 0 else value.item(),
            )

        # Compute ticket-aware logit boost
        logit_boost = self._compute_logit_boost(mask)

        if self.deterministic:
            with torch.no_grad():
                dist, value = self.model(state_batch, mask_batch)
                if logit_boost is not None:
                    # Apply boost: get raw logits, add boost, re-create distribution
                    boosted_logits = dist.logits.squeeze(0) + logit_boost
                    boosted_logits = boosted_logits.masked_fill(~mask, float('-inf'))
                    action = boosted_logits.argmax(dim=-1).unsqueeze(0)
                else:
                    action = dist.probs.argmax(dim=-1)
                log_prob = dist.log_prob(action)
                entropy = dist.entropy()
        else:
            if logit_boost is not None:
                # Apply boost during training: get logits, add boost, sample
                with torch.no_grad():
                    features = self.model.shared(state_batch)
                    raw_logits = self.model.policy_head(features).squeeze(0)
                    value_out = self.model.value_head(features)
                boosted_logits = raw_logits + logit_boost
                boosted_logits = boosted_logits.masked_fill(~mask, float('-inf'))
                from torch.distributions import Categorical
                boosted_dist = Categorical(logits=boosted_logits)
                action = boosted_dist.sample()
                # Log prob from ORIGINAL model (for correct PPO importance sampling)
                orig_dist = Categorical(logits=raw_logits.masked_fill(~mask, float('-inf')))
                log_prob = orig_dist.log_prob(action)
                entropy = orig_dist.entropy()
                value = value_out
            else:
                action, log_prob, entropy, value = self.model.get_action_and_value(
                    state_batch, mask_batch
                )

        return (
            action.item(),
            log_prob.item(),
            entropy.item(),
            value.item() if value.dim() > 0 else value.item(),
        )

    def finalize_trajectory(self, my_score: int, opp_score: int, reward_cfg: dict = None):
        """Assign terminal rewards to the trajectory after game ends.

        Args:
            my_score: This player's final score.
            opp_score: Opponent's final score.
            reward_cfg: Optional reward config with keys:
                reward_mode: "score" (use final score) or "win" (win/loss binary)
                score_scale: scale factor for score-based reward (default 0.01)
                win_reward, loss_reward, draw_reward: for win mode
                score_margin_bonus: bonus per point margin (for win mode)
        """
        if not self.trajectory:
            return

        cfg = reward_cfg or {}
        mode = cfg.get("reward_mode", "score")

        if mode == "score":
            # Direct score-based reward: final score normalized
            score_scale = cfg.get("score_scale", 0.01)
            terminal = my_score * score_scale
        else:
            # Win/loss binary reward
            win_r = cfg.get("win_reward", 1.0)
            loss_r = cfg.get("loss_reward", -1.0)
            draw_r = cfg.get("draw_reward", 0.0)
            margin_scale = cfg.get("score_margin_bonus", 0.005)

            if my_score > opp_score:
                terminal = win_r
            elif my_score < opp_score:
                terminal = loss_r
            else:
                terminal = draw_r
            terminal += (my_score - opp_score) * margin_scale

        # Mark last step as done with terminal reward
        self.trajectory[-1].done = True
        self.trajectory[-1].reward += terminal
