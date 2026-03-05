"""Game orchestrator for tCHu."""

from __future__ import annotations
from typing import Dict, List
import random

from .player import Player, TurnKind
from .player_id import PlayerId, ALL as ALL_PLAYERS
from .game_state import GameState
from .player_state import PlayerState
from .route import Route, Level
from .card import Card
from .ticket import Ticket
from .trail import Trail
from .sorted_bag import SortedBag
from . import constants


class Info:
    """Simple info message generator for a player."""

    def __init__(self, player_name: str):
        self.name = player_name

    def will_play_first(self) -> str:
        return f"{self.name} will play first."

    def kept_tickets(self, count: int) -> str:
        return f"{self.name} kept {count} ticket(s)."

    def can_play(self) -> str:
        return f"It's {self.name}'s turn."

    def drew_tickets(self, count: int) -> str:
        return f"{self.name} drew {count} ticket(s)."

    def drew_blind_card(self) -> str:
        return f"{self.name} drew a card from the deck."

    def drew_visible_card(self, card: Card) -> str:
        return f"{self.name} drew a visible {card.name} card."

    def claimed_route(self, route: Route, cards: SortedBag[Card]) -> str:
        return f"{self.name} claimed {route} using {len(cards)} card(s)."

    def attempts_tunnel_claim(self, route: Route, cards: SortedBag[Card]) -> str:
        return f"{self.name} attempts to claim tunnel {route}."

    def drew_additional_cards(self, cards: SortedBag[Card], additional: int) -> str:
        return f"Additional cards drawn: {additional} matching card(s) required."

    def did_not_claim_route(self, route: Route) -> str:
        return f"{self.name} did not claim {route}."

    def last_turn_begins(self, car_count: int) -> str:
        return f"{self.name} has only {car_count} car(s) left. Last turn begins!"

    def gets_longest_trail_bonus(self, trail: Trail) -> str:
        return f"{self.name} gets the longest trail bonus ({trail.length})!"

    def won(self, points: int, loser_points: int) -> str:
        return f"{self.name} wins with {points} points vs {loser_points}!"

    @staticmethod
    def draw(names: List[str], points: int) -> str:
        return f"Draw between {' and '.join(names)} with {points} points each!"


class Game:
    """
    Main game orchestrator.

    This class is not instantiable - use the static play() method.
    """

    def __init__(self):
        raise RuntimeError("Game is not instantiable")

    @staticmethod
    def play(
        players: Dict[PlayerId, Player],
        player_names: Dict[PlayerId, str],
        tickets: SortedBag[Ticket],
        rng: random.Random,
    ) -> Dict[PlayerId, int]:
        """
        Play a complete game of tCHu.

        Args:
            players: The player implementations, indexed by ID
            player_names: Player names, indexed by ID
            tickets: All tickets to use in the game
            rng: Random number generator

        Returns:
            Final scores for each player

        Raises:
            ValueError: If players or player_names don't have exactly 2 entries
        """
        if len(players) != 2 or len(player_names) != 2:
            raise ValueError("Must have exactly 2 players")

        # Create info objects
        infos = {pid: Info(player_names[pid]) for pid in ALL_PLAYERS}

        # Initialize players
        for pid in ALL_PLAYERS:
            players[pid].init_players(pid, player_names)

        # Create initial game state
        game_state = GameState.initial(tickets, rng)

        # Inform players of first player
        _send_info(players, infos[game_state.current_player_id].will_play_first())

        # Initial ticket choice for each player
        for pid in ALL_PLAYERS:
            players[pid].set_initial_ticket_choice(
                game_state.top_tickets(constants.INITIAL_TICKETS_COUNT)
            )
            game_state = game_state.without_top_tickets(constants.INITIAL_TICKETS_COUNT)

        _update_state(players, game_state)

        # Players choose initial tickets (must keep at least 3)
        for pid in ALL_PLAYERS:
            chosen = players[pid].choose_initial_tickets()
            min_keep = constants.INITIAL_TICKETS_COUNT - constants.DISCARDABLE_TICKETS_COUNT
            if len(chosen) < min_keep:
                raise ValueError(
                    f"Player must keep at least {min_keep} initial tickets, kept {len(chosen)}"
                )
            game_state = game_state.with_initially_chosen_tickets(pid, chosen)

        # Announce how many tickets each player kept
        for pid in ALL_PLAYERS:
            count = game_state.player_state_full(pid).ticket_count
            _send_info(players, infos[pid].kept_tickets(count))

        # Main game loop
        last_turn_announced = False
        max_turns = 300  # Safety: prevent infinite loops with random players

        while True:
            max_turns -= 1
            if max_turns <= 0:
                break  # Force end if game runs too long
            current_player = game_state.current_player_id
            player = players[current_player]
            info = infos[current_player]

            _update_state(players, game_state)
            _send_info(players, info.can_play())

            # Retry loop: if claim route fails validation, let player try again
            for _attempt in range(5):
                turn_kind = player.next_turn()

                if turn_kind == TurnKind.DRAW_TICKETS:
                    game_state = _handle_draw_tickets(players, game_state, player, info)
                    break
                elif turn_kind == TurnKind.DRAW_CARDS:
                    game_state = _handle_draw_cards(players, game_state, player, info, rng)
                    break
                elif turn_kind == TurnKind.CLAIM_ROUTE:
                    game_state, success = _handle_claim_route(players, game_state, player, info, rng)
                    if success:
                        break
                    # Failed claim — update state and let player try again
                    _update_state(players, game_state)
                    _send_info(players, info.can_play())
                else:
                    break

            # Check if last turn begins
            if not last_turn_announced and game_state.last_turn_begins():
                _send_info(
                    players,
                    info.last_turn_begins(game_state.current_player_state_full().car_count()),
                )
                last_turn_announced = True

            # Check if game is over
            if game_state.last_player == current_player:
                break

            game_state = game_state.for_next_turn()

        # Final update
        _update_state(players, game_state)

        # Calculate final scores
        points: Dict[PlayerId, int] = {}
        longest_trails: Dict[PlayerId, Trail] = {}

        for pid in ALL_PLAYERS:
            ps = game_state.player_state_full(pid)
            longest_trails[pid] = Trail.longest(list(ps.routes))
            points[pid] = ps.final_points()

        # Determine longest trail winner(s)
        max_trail_length = max(t.length for t in longest_trails.values())

        for pid in ALL_PLAYERS:
            trail = longest_trails[pid]
            if trail.length == max_trail_length:
                _send_info(players, infos[pid].gets_longest_trail_bonus(trail))
                points[pid] += constants.LONGEST_TRAIL_BONUS_POINTS

        # Announce winner
        p1_points = points[PlayerId.PLAYER_1]
        p2_points = points[PlayerId.PLAYER_2]

        if p1_points > p2_points:
            _send_info(players, infos[PlayerId.PLAYER_1].won(p1_points, p2_points))
        elif p2_points > p1_points:
            _send_info(players, infos[PlayerId.PLAYER_2].won(p2_points, p1_points))
        else:
            _send_info(
                players,
                Info.draw(
                    [player_names[PlayerId.PLAYER_1], player_names[PlayerId.PLAYER_2]],
                    p1_points,
                ),
            )

        return points


def _send_info(players: Dict[PlayerId, Player], info: str) -> None:
    """Send info to all players."""
    for player in players.values():
        player.receive_info(info)


def _update_state(players: Dict[PlayerId, Player], game_state: GameState) -> None:
    """Update all players with current state."""
    for pid in ALL_PLAYERS:
        players[pid].update_state(game_state, game_state.player_state_full(pid))


def _handle_draw_tickets(
    players: Dict[PlayerId, Player],
    game_state: GameState,
    player: Player,
    info: Info,
) -> GameState:
    """Handle a draw tickets turn."""
    # Safety check - if not enough tickets, return unchanged state
    if not game_state.can_draw_tickets():
        _send_info(players, "No tickets available to draw")
        return game_state

    drawn = game_state.top_tickets(constants.IN_GAME_TICKETS_COUNT)
    _send_info(players, info.drew_tickets(constants.IN_GAME_TICKETS_COUNT))

    chosen = player.choose_tickets(drawn)
    min_keep = constants.IN_GAME_TICKETS_COUNT - constants.DISCARDABLE_TICKETS_COUNT
    if len(chosen) < min_keep:
        raise ValueError(
            f"Player must keep at least {min_keep} ticket(s), kept {len(chosen)}"
        )
    _send_info(players, info.kept_tickets(len(chosen)))

    return game_state.without_top_tickets(constants.IN_GAME_TICKETS_COUNT).with_chosen_additional_tickets(drawn, chosen)


def _handle_draw_cards(
    players: Dict[PlayerId, Player],
    game_state: GameState,
    player: Player,
    info: Info,
    rng: random.Random,
) -> GameState:
    """Handle a draw cards turn."""
    # Safety check - deck + discards must be >= 5 (tCHu rule)
    if not game_state.can_draw_cards():
        _send_info(players, "Not enough cards available to draw")
        return game_state

    for i in range(2):
        game_state = game_state.with_cards_deck_recreated_if_needed(rng)

        # Check if we can draw at all (deck must have at least 1 card for any draw)
        if game_state.card_state.is_deck_empty:
            # No cards to draw - skip this draw
            break

        slot = player.draw_slot()

        if slot == constants.DECK_SLOT:
            game_state = game_state.with_blindly_drawn_card()
            _send_info(players, info.drew_blind_card())
        else:
            card = game_state.card_state.face_up_card(slot)

            # Face-up locomotive on second draw is forbidden
            if i == 1 and card == Card.LOCOMOTIVE:
                # Reject: draw from deck instead as fallback
                if not game_state.card_state.is_deck_empty:
                    game_state = game_state.with_blindly_drawn_card()
                    _send_info(players, info.drew_blind_card())
                break

            _send_info(players, info.drew_visible_card(card))
            game_state = game_state.with_drawn_face_up_card(slot)

            # Face-up locomotive counts as 2 draws — end turn
            if card == Card.LOCOMOTIVE:
                break

        if i == 0:
            _update_state(players, game_state)

    return game_state


def _is_double_route_blocked(route: Route, claimed_routes: List[Route]) -> bool:
    """Check if the other half of a double route is already claimed (2-player rule)."""
    for claimed in claimed_routes:
        if claimed == route:
            continue
        if (claimed.station1 == route.station1 and claimed.station2 == route.station2) or \
           (claimed.station1 == route.station2 and claimed.station2 == route.station1):
            return True
    return False


def _handle_claim_route(
    players: Dict[PlayerId, Player],
    game_state: GameState,
    player: Player,
    info: Info,
    rng: random.Random,
) -> tuple:
    """Handle a claim route turn. Returns (game_state, success)."""
    route = player.claimed_route()
    initial_cards = player.initial_claim_cards()
    # Validate: route not already claimed
    claimed = game_state.claimed_routes()
    if route in claimed:
        _send_info(players, info.did_not_claim_route(route))
        return game_state, False

    # Validate: double route not blocked (2-player rule)
    if _is_double_route_blocked(route, claimed):
        _send_info(players, info.did_not_claim_route(route))
        return game_state, False

    # Validate: player has enough cars
    ps = game_state.current_player_state_full()
    if ps.car_count() < route.length:
        _send_info(players, info.did_not_claim_route(route))
        return game_state, False

    # Validate: initial_cards is a valid claim combination for this route
    if initial_cards not in route.possible_claim_cards():
        _send_info(players, info.did_not_claim_route(route))
        return game_state, False

    # Validate: player actually has these cards
    if not ps.cards().contains_bag(initial_cards):
        _send_info(players, info.did_not_claim_route(route))
        return game_state, False

    if route.level == Level.OVERGROUND:
        # Surface route - just claim it
        _send_info(players, info.claimed_route(route, initial_cards))
        return game_state.with_claimed_route(route, initial_cards), True
    else:
        # Tunnel - draw additional cards
        _send_info(players, info.attempts_tunnel_claim(route, initial_cards))

        # Draw 3 cards for tunnel attempt (or fewer if not enough cards available)
        drawn_cards_list: List[Card] = []
        for _ in range(constants.ADDITIONAL_TUNNEL_CARDS):
            game_state = game_state.with_cards_deck_recreated_if_needed(rng)
            if game_state.card_state.is_deck_empty:
                break  # No more cards to draw
            drawn_cards_list.append(game_state.top_card())
            game_state = game_state.without_top_card()

        drawn_cards = SortedBag.from_iterable(drawn_cards_list)
        additional_count = route.additional_claim_cards_count(initial_cards, drawn_cards)
        _send_info(players, info.drew_additional_cards(drawn_cards, additional_count))

        if additional_count == 0:
            # No additional cards needed
            _send_info(players, info.claimed_route(route, initial_cards))
            return game_state.with_claimed_route(route, initial_cards).with_more_discarded_cards(
                drawn_cards
            ), True

        # Need additional cards
        current_state = game_state.current_player_state_full()
        possible_additional = current_state.possible_additional_cards(
            additional_count, initial_cards, drawn_cards
        )

        if not possible_additional:
            # Player can't afford additional cards
            _send_info(players, info.did_not_claim_route(route))
            return game_state.with_more_discarded_cards(drawn_cards), True  # turn consumed (tunnel cards drawn)

        additional_cards = player.choose_additional_cards(possible_additional)

        if additional_cards.is_empty():
            # Player chose not to claim
            _send_info(players, info.did_not_claim_route(route))
            return game_state.with_more_discarded_cards(drawn_cards), True  # turn consumed (tunnel cards drawn)

        # Claim with additional cards
        all_cards = initial_cards.union(additional_cards)
        _send_info(players, info.claimed_route(route, all_cards))
        return game_state.with_claimed_route(route, all_cards).with_more_discarded_cards(drawn_cards), True
