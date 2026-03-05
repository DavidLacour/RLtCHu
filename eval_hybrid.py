#!/usr/bin/env python3
"""Hybrid player v4: RL model + graph-based ticket strategy.

Key improvements over v2/v3:
- Adaptive ticket boost weight (low early, high late)
- Forced ticket drawing when current tickets are completed
- Graph-based choose_tickets (keep only tickets with progress)
- Proper length weighting in boost formula
"""
import sys
import random
import torch
from typing import Optional

from tchu.ai.rl.model import PolicyValueNet
from tchu.ai.rl.rl_player import RLPlayer
from tchu.ai.rl.state_encoder import (
    STATE_DIM, ACTION_DIM, ALL_ROUTES, NUM_ROUTES,
    compute_ticket_data, best_ticket_combo, _build_available_adj,
    _dijkstra_with_path, ALL_PAIRS_DIST,
    encode_state, compute_action_mask, ROUTE_COLOR_CARD,
    ACTION_DRAW_DECK, ACTION_DRAW_SLOT_BASE,
    ACTION_CLAIM_ROUTE_BASE, ACTION_DRAW_TICKETS,
)
from tchu.game.game import Game
from tchu.game.player import TurnKind
from tchu.game.player_id import PlayerId
from tchu.game.sorted_bag import SortedBag
from tchu.game.card import Card
from tchu.game.station_partition import StationPartitionBuilder
from tchu.game import ch_map, constants


class TicketHybridPlayer(RLPlayer):
    """RL player with comprehensive ticket-aware overrides."""

    def __init__(self, model, device, boost_weight=50.0,
                 adaptive=False, draw_extra_tickets=False,
                 force_ticket_routes=False,
                 **kwargs):
        kwargs.setdefault('deterministic', True)
        kwargs.setdefault('collect_trajectory', False)
        kwargs.setdefault('use_synergy_tickets', True)
        super().__init__(model, device, **kwargs)
        self.boost_weight = boost_weight
        self.adaptive = adaptive
        self.draw_extra_tickets = draw_extra_tickets
        self.force_ticket_routes = force_ticket_routes

    def _get_weight(self) -> float:
        if not self.adaptive:
            return self.boost_weight
        # Adaptive: ramp up boost as game progresses
        cars = self.own_state.car_count() if self.own_state else 40
        progress = max(0.0, min(1.0, 1.0 - (cars - 2) / 38.0))
        t = progress ** 1.5
        return 5.0 + t * (self.boost_weight - 5.0)

    def _ticket_completion_info(self):
        """Return (n_completed, n_total, completion_rate)."""
        if self._cached_ticket_data is None:
            return 0, 0, 0.0
        per_ticket = self._cached_ticket_data.get('per_ticket', [])
        n_completed = sum(1 for t in per_ticket if t[0])
        n_total = len(per_ticket)
        rate = n_completed / max(n_total, 1)
        return n_completed, n_total, rate

    def next_turn(self) -> TurnKind:
        """Override: ticket-aware route claiming with optional forced ticket draws."""
        self._is_second_draw = False
        self._first_draw_done = False
        self._cached_slot = None
        self._cached_route = None

        # Check if we should force draw tickets
        if self.draw_extra_tickets and self.game_state.can_draw_tickets():
            n_comp, n_total, rate = self._ticket_completion_info()
            # Draw more tickets if we've completed most current ones
            # and we still have enough cars to claim routes
            cars = self.own_state.car_count() if self.own_state else 0
            if rate >= 0.5 and n_total > 0 and cars > 10:
                self.ticket_draws += 1
                return TurnKind.DRAW_TICKETS

        if self.force_ticket_routes:
            return self._force_ticket_route_turn()

        return self._boosted_turn()

    def _force_ticket_route_turn(self) -> TurnKind:
        """Force claim the best ticket-relevant route if available."""
        if self._cached_ticket_data is not None:
            rtv = self._cached_ticket_data.get('route_ticket_value', [])
            best_ri = -1
            best_score = -1.0

            for ri in range(NUM_ROUTES):
                if rtv[ri] <= 0:
                    continue
                route = ALL_ROUTES[ri]
                # Check claimable
                if self.own_state is None:
                    continue
                if self.own_state.car_count() < route.length:
                    continue
                my_ids = {r.id for r in self.own_state.routes}
                if route.id in my_ids:
                    continue
                opp_pub = self.game_state.player_state(self.own_id.next())
                if route.id in {r.id for r in opp_pub.routes}:
                    continue
                if not self.own_state.possible_claim_cards(route):
                    continue
                # Score combining ticket relevance and route length
                score = rtv[ri] + route.claim_points() * 0.5
                if score > best_score:
                    best_score = score
                    best_ri = ri

            if best_ri >= 0:
                self._cached_route = ALL_ROUTES[best_ri]
                return TurnKind.CLAIM_ROUTE

        # No ticket route available, use boosted RL
        return self._boosted_turn()

    def _boosted_turn(self) -> TurnKind:
        """RL model with ticket-relevance boost on route logits."""
        state_t = encode_state(
            self.game_state, self.own_state, self.own_id, "main",
            ticket_data=self._cached_ticket_data,
        ).to(self.device)
        mask_t = compute_action_mask(
            self.game_state, self.own_state, "main"
        ).to(self.device)

        with torch.no_grad():
            features = self.model.shared(state_t.unsqueeze(0))
            logits = self.model.policy_head(features).squeeze(0).clone()

        weight = self._get_weight()
        if self._cached_ticket_data is not None:
            rtv = self._cached_ticket_data.get('route_ticket_value', [])
            for ri in range(min(len(ALL_ROUTES), len(rtv))):
                if rtv[ri] > 0 and mask_t[ACTION_CLAIM_ROUTE_BASE + ri].item():
                    route = ALL_ROUTES[ri]
                    boost = weight * (rtv[ri] / 15.0)
                    boost *= (1.0 + route.length / 6.0)
                    logits[ACTION_CLAIM_ROUTE_BASE + ri] += boost

        # Suppress ticket drawing (handled by forced draw logic above)
        mask_t[ACTION_DRAW_TICKETS] = False

        logits = logits.masked_fill(~mask_t, float('-inf'))
        action = logits.argmax().item()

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
        else:
            return TurnKind.DRAW_CARDS  # fallback

    def choose_tickets(self, options: SortedBag) -> SortedBag:
        """Graph-based ticket selection: keep tickets with most progress."""
        if len(options) <= 1:
            return options

        if self.own_state is None or self.game_state is None:
            # Fallback: keep lowest-value (safest)
            sorted_t = sorted(options, key=lambda t: max(tr.points for tr in t.trips))
            return SortedBag.from_iterable(sorted_t[:1])

        # Compute connectivity with current routes
        builder = StationPartitionBuilder(ch_map.STATION_COUNT)
        for route in self.own_state.routes:
            builder.connect(route.station1, route.station2)
        connectivity = builder.build()

        my_route_ids = {r.id for r in self.own_state.routes}
        opp_pub = self.game_state.player_state(self.own_id.next())
        opp_route_ids = {r.id for r in opp_pub.routes}
        avail_adj = _build_available_adj(my_route_ids, opp_route_ids)

        # Score each offered ticket
        scored = []
        for ticket in options:
            best_score = -999.0
            for trip in ticket.trips:
                s1, s2 = trip.from_station.id, trip.to_station.id
                if connectivity.connected(trip.from_station, trip.to_station):
                    # Already completed!
                    best_score = trip.points * 2.0
                    break
                remaining, _ = _dijkstra_with_path(avail_adj, s1, s2)
                total = ALL_PAIRS_DIST.get((s1, s2), ALL_PAIRS_DIST.get((s2, s1), 99))
                if remaining < float('inf') and total > 0:
                    progress = 1.0 - remaining / total
                    # Score: value * progress (prefer high-value, nearly-done tickets)
                    best_score = max(best_score, trip.points * (0.2 + progress))
                else:
                    best_score = max(best_score, -trip.points * 0.5)  # penalty for unreachable
            scored.append((best_score, ticket))

        # Keep best ticket(s)
        scored.sort(reverse=True)
        # Keep tickets with positive score, minimum 1
        to_keep = [t for s, t in scored if s > 0]
        if not to_keep:
            to_keep = [scored[0][1]]  # Keep best even if negative
        return SortedBag.from_iterable(to_keep)


def evaluate_hybrid(model, n=50, **player_kwargs):
    """Evaluate hybrid player in self-play."""
    total_score = 0
    total_routes = 0
    total_tickets = 0
    completed_total = 0
    tickets_total = 0
    total_trail = 0
    total_tkt_draws = 0

    for i in range(n):
        rng = random.Random(i * 7919)
        p1 = TicketHybridPlayer(model, 'cpu', **player_kwargs)
        p2 = TicketHybridPlayer(model, 'cpu', **player_kwargs)
        players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
        names = {PlayerId.PLAYER_1: 'S1', PlayerId.PLAYER_2: 'S2'}
        tickets = SortedBag.from_iterable(ch_map.tickets())
        scores = Game.play(players, names, tickets, rng)

        for pid, pl in [(PlayerId.PLAYER_1, p1), (PlayerId.PLAYER_2, p2)]:
            ps = pl.own_state
            total_score += scores[pid]
            total_tkt_draws += pl.ticket_draws
            if ps:
                total_routes += ps.claim_points()
                total_tickets += ps.ticket_points()
                td = compute_ticket_data(ps, pl.game_state, pid)
                for done, _, _, _, _ in td['per_ticket']:
                    tickets_total += 1
                    if done:
                        completed_total += 1

    cnt = 2 * n
    return {
        "avg_score": total_score / cnt,
        "avg_routes": total_routes / cnt,
        "avg_tickets": total_tickets / cnt,
        "avg_tkt_draws": total_tkt_draws / cnt,
        "completion_rate": completed_total / max(tickets_total, 1),
        "completed": completed_total,
        "total_tickets": tickets_total,
    }


def main():
    model = PolicyValueNet(STATE_DIM, ACTION_DIM, hidden_dim=512)
    ckpt = torch.load('models/rl_score80/checkpoint_best.pt',
                       map_location='cpu', weights_only=False)
    model.load_state_dict(ckpt['model_state_dict'])
    model.eval()

    n = 100
    print(f"Evaluating with {n} games each\n")

    # Baseline
    r = evaluate_hybrid(model, n=n, boost_weight=0.0)
    print(f"Baseline (no boost, synergy tickets):   score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Constant boost (v2-style formula with 1+len/6)
    for w in [30, 50, 80, 120]:
        r = evaluate_hybrid(model, n=n, boost_weight=w)
        print(f"Boost w={w:<3}:                            score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
        sys.stdout.flush()

    # Force ticket routes (always claim ticket route if available)
    r = evaluate_hybrid(model, n=n, force_ticket_routes=True, boost_weight=50)
    print(f"Force ticket routes + boost=50:          score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Force ticket routes + extra ticket draws
    r = evaluate_hybrid(model, n=n, force_ticket_routes=True, boost_weight=50, draw_extra_tickets=True)
    print(f"Force tkt routes + draw extra tickets:   score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Adaptive weight
    r = evaluate_hybrid(model, n=n, boost_weight=120, adaptive=True)
    print(f"Adaptive 5→120:                          score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Adaptive + draw extra
    r = evaluate_hybrid(model, n=n, boost_weight=120, adaptive=True, draw_extra_tickets=True)
    print(f"Adaptive 5→120 + draw extra:             score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Force + adaptive + extra draws
    r = evaluate_hybrid(model, n=n, force_ticket_routes=True, boost_weight=120, adaptive=True, draw_extra_tickets=True)
    print(f"Force + adaptive 5→120 + draw extra:     score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
    sys.stdout.flush()

    # Very high boost
    for w in [200, 300, 500]:
        r = evaluate_hybrid(model, n=n, boost_weight=w)
        print(f"Boost w={w:<3}:                            score={r['avg_score']:.1f} routes={r['avg_routes']:.1f} tkt={r['avg_tickets']:.1f} comp={r['completion_rate']:.0%} draws={r['avg_tkt_draws']:.1f}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
