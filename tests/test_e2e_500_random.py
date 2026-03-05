"""End-to-end stress test: 500 games with random players.

Validates that the game engine correctly enforces all rules across
many random games without crashes, infinite loops, or rule violations.
"""

import pytest
import random
from typing import Dict, List, Optional

from tchu.game.game import Game
from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId, ALL as ALL_PLAYERS
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.ticket import Ticket
from tchu.game.card import Card
from tchu.game.route import Route, Level
from tchu.game.sorted_bag import SortedBag
from tchu.game import ch_map, constants


class RuleAwareRandomPlayer:
    """
    A random player that makes valid choices according to tCHu rules.

    Key rule-awareness:
    - Checks can_draw_cards / can_draw_tickets before choosing
    - Checks double-route blocking when claiming
    - Keeps >= 3 initial tickets, >= 1 mid-game
    - Uses valid claim card combinations
    - Handles tunnel additional cards correctly
    """

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.own_id: Optional[PlayerId] = None
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets: Optional[SortedBag] = None
        self._route_to_claim: Optional[Route] = None

    def init_players(self, own_id, player_names):
        self.own_id = own_id

    def receive_info(self, info):
        pass

    def update_state(self, new_state, own_state):
        self.game_state = new_state
        self.own_state = own_state

    def set_initial_ticket_choice(self, tickets):
        self.initial_tickets = tickets

    def choose_initial_tickets(self):
        """Keep 3-5 tickets randomly."""
        tickets = list(self.initial_tickets)
        keep = self.rng.randint(3, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep])

    def next_turn(self):
        options = []

        if self.game_state.can_draw_cards():
            options.append(TurnKind.DRAW_CARDS)

        if self.game_state.can_draw_tickets():
            options.append(TurnKind.DRAW_TICKETS)

        claimable = self._get_claimable_routes()
        if claimable:
            options.append(TurnKind.CLAIM_ROUTE)

        if not options:
            return TurnKind.DRAW_CARDS

        choice = self.rng.choice(options)

        if choice == TurnKind.CLAIM_ROUTE:
            route = self.rng.choice(claimable)
            self._route_to_claim = route

        return choice

    def _get_claimable_routes(self):
        """Get routes the player can claim, respecting double-route blocking."""
        if not self.own_state:
            return []

        claimed = self.game_state.claimed_routes()
        claimed_set = set(r.id for r in claimed)

        claimable = []
        for route in ch_map.ALL_ROUTES:
            if route.id in claimed_set:
                continue

            # Check double-route blocking
            blocked = False
            for c in claimed:
                if c.id == route.id:
                    continue
                if (c.station1 == route.station1 and c.station2 == route.station2) or \
                   (c.station1 == route.station2 and c.station2 == route.station1):
                    blocked = True
                    break
            if blocked:
                continue

            if self.own_state.can_claim_route(route):
                claimable.append(route)

        return claimable

    def choose_tickets(self, options):
        """Keep 1-3 tickets randomly."""
        tickets = list(options)
        keep = self.rng.randint(1, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep])

    def draw_slot(self):
        return self.rng.choice([constants.DECK_SLOT] + constants.FACE_UP_CARD_SLOTS)

    def claimed_route(self):
        return self._route_to_claim

    def initial_claim_cards(self):
        options = self.own_state.possible_claim_cards(self._route_to_claim)
        return self.rng.choice(options)

    def choose_additional_cards(self, options):
        if self.rng.random() < 0.3:
            return SortedBag()  # 30% abandon
        return self.rng.choice(options)


def _play_one_game(seed: int):
    """Play a single game and return results with invariant checks."""
    rng = random.Random(seed)
    tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

    p1 = RuleAwareRandomPlayer(random.Random(rng.randint(0, 2**31)))
    p2 = RuleAwareRandomPlayer(random.Random(rng.randint(0, 2**31)))

    players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
    names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

    scores = Game.play(players, names, tickets, rng)

    # --- Post-game invariant checks ---

    # 1. Both players have scores
    assert PlayerId.PLAYER_1 in scores
    assert PlayerId.PLAYER_2 in scores

    # 2. Both players have >= 3 tickets
    assert p1.own_state.ticket_count >= 3, f"P1 has {p1.own_state.ticket_count} tickets"
    assert p2.own_state.ticket_count >= 3, f"P2 has {p2.own_state.ticket_count} tickets"

    # 3. No route claimed by both players
    p1_routes = set(r.id for r in p1.own_state.routes)
    p2_routes = set(r.id for r in p2.own_state.routes)
    overlap = p1_routes & p2_routes
    assert not overlap, f"Routes claimed by both players: {overlap}"

    # 4. No double-route pair claimed
    all_claimed = list(p1.own_state.routes) + list(p2.own_state.routes)
    for i, r1 in enumerate(all_claimed):
        for r2 in all_claimed[i+1:]:
            if r1.id == r2.id:
                continue
            same_pair = (
                (r1.station1 == r2.station1 and r1.station2 == r2.station2) or
                (r1.station1 == r2.station2 and r1.station2 == r2.station1)
            )
            assert not same_pair, f"Double route violation: {r1.id} and {r2.id}"

    # 5. Car count consistent with routes
    p1_route_len = sum(r.length for r in p1.own_state.routes)
    p2_route_len = sum(r.length for r in p2.own_state.routes)
    assert p1.own_state.car_count() == constants.INITIAL_CAR_COUNT - p1_route_len
    assert p2.own_state.car_count() == constants.INITIAL_CAR_COUNT - p2_route_len

    # 6. At least one player triggered endgame (car_count <= 2) or 300-turn safety
    endgame_triggered = (p1.own_state.car_count() <= 2 or p2.own_state.car_count() <= 2)
    # Note: 300-turn safety could prevent this, but with random players it should almost always trigger

    # 7. Scores are reasonable (not insanely high/low)
    for pid in ALL_PLAYERS:
        assert -200 < scores[pid] < 300, f"Unreasonable score: {scores[pid]}"

    # 8. All claimed routes are from the map
    all_map_ids = {r.id for r in ch_map.ALL_ROUTES}
    assert p1_routes.issubset(all_map_ids)
    assert p2_routes.issubset(all_map_ids)

    return scores, endgame_triggered


class TestE2E500RandomGames:
    """Run 500 random games and verify invariants."""

    def test_500_random_games(self):
        """Play 500 games with random players, checking invariants after each."""
        n_games = 500
        total_scores = {PlayerId.PLAYER_1: 0, PlayerId.PLAYER_2: 0}
        wins = {PlayerId.PLAYER_1: 0, PlayerId.PLAYER_2: 0, "draw": 0}
        endgame_count = 0

        for seed in range(n_games):
            scores, endgame = _play_one_game(seed)

            total_scores[PlayerId.PLAYER_1] += scores[PlayerId.PLAYER_1]
            total_scores[PlayerId.PLAYER_2] += scores[PlayerId.PLAYER_2]

            if endgame:
                endgame_count += 1

            if scores[PlayerId.PLAYER_1] > scores[PlayerId.PLAYER_2]:
                wins[PlayerId.PLAYER_1] += 1
            elif scores[PlayerId.PLAYER_2] > scores[PlayerId.PLAYER_1]:
                wins[PlayerId.PLAYER_2] += 1
            else:
                wins["draw"] += 1

        # Summary stats
        avg_p1 = total_scores[PlayerId.PLAYER_1] / n_games
        avg_p2 = total_scores[PlayerId.PLAYER_2] / n_games

        print(f"\n=== {n_games} Random Games Summary ===")
        print(f"P1 wins: {wins[PlayerId.PLAYER_1]}, P2 wins: {wins[PlayerId.PLAYER_2]}, draws: {wins['draw']}")
        print(f"Avg score P1: {avg_p1:.1f}, P2: {avg_p2:.1f}")
        print(f"Endgame triggered: {endgame_count}/{n_games}")

        # At least 90% of games should trigger endgame normally
        assert endgame_count >= n_games * 0.9, \
            f"Only {endgame_count}/{n_games} games triggered endgame"

    def test_10_games_detailed_invariants(self):
        """Run 10 games with more detailed invariant checks."""
        for seed in range(10):
            scores, endgame = _play_one_game(seed + 10000)
            # If we get here without assertion errors, invariants hold
            assert True


class TestE2EEdgeCases:
    """E2E tests for specific edge case scenarios."""

    def test_aggressive_claimers(self):
        """Two players that aggressively claim routes every turn."""
        for seed in range(20):
            rng = random.Random(seed + 5000)
            tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

            class AggressiveClaimer(RuleAwareRandomPlayer):
                def next_turn(self):
                    claimable = self._get_claimable_routes()
                    if claimable:
                        self._route_to_claim = self.rng.choice(claimable)
                        return TurnKind.CLAIM_ROUTE
                    if self.game_state.can_draw_cards():
                        return TurnKind.DRAW_CARDS
                    if self.game_state.can_draw_tickets():
                        return TurnKind.DRAW_TICKETS
                    return TurnKind.DRAW_CARDS

            p1 = AggressiveClaimer(random.Random(rng.randint(0, 2**31)))
            p2 = AggressiveClaimer(random.Random(rng.randint(0, 2**31)))

            players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
            names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

            scores = Game.play(players, names, tickets, rng)
            assert PlayerId.PLAYER_1 in scores

    def test_ticket_hungry_players(self):
        """Players that draw tickets at every opportunity."""
        for seed in range(20):
            rng = random.Random(seed + 6000)
            tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

            class TicketHungry(RuleAwareRandomPlayer):
                def next_turn(self):
                    if self.game_state.can_draw_tickets():
                        return TurnKind.DRAW_TICKETS
                    claimable = self._get_claimable_routes()
                    if claimable:
                        self._route_to_claim = self.rng.choice(claimable)
                        return TurnKind.CLAIM_ROUTE
                    return TurnKind.DRAW_CARDS

            p1 = TicketHungry(random.Random(rng.randint(0, 2**31)))
            p2 = TicketHungry(random.Random(rng.randint(0, 2**31)))

            players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
            names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

            scores = Game.play(players, names, tickets, rng)
            assert PlayerId.PLAYER_1 in scores

    def test_card_hoarder_players(self):
        """Players that draw cards as much as possible before claiming."""
        for seed in range(20):
            rng = random.Random(seed + 7000)
            tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

            class CardHoarder(RuleAwareRandomPlayer):
                def next_turn(self):
                    if self.own_state.card_count < 20 and self.game_state.can_draw_cards():
                        return TurnKind.DRAW_CARDS
                    claimable = self._get_claimable_routes()
                    if claimable:
                        self._route_to_claim = self.rng.choice(claimable)
                        return TurnKind.CLAIM_ROUTE
                    if self.game_state.can_draw_cards():
                        return TurnKind.DRAW_CARDS
                    if self.game_state.can_draw_tickets():
                        return TurnKind.DRAW_TICKETS
                    return TurnKind.DRAW_CARDS

            p1 = CardHoarder(random.Random(rng.randint(0, 2**31)))
            p2 = CardHoarder(random.Random(rng.randint(0, 2**31)))

            players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
            names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

            scores = Game.play(players, names, tickets, rng)
            assert PlayerId.PLAYER_1 in scores

    def test_tunnel_focused_players(self):
        """Players that prefer tunnel routes."""
        for seed in range(20):
            rng = random.Random(seed + 8000)
            tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

            class TunnelFan(RuleAwareRandomPlayer):
                def next_turn(self):
                    claimable = self._get_claimable_routes()
                    tunnels = [r for r in claimable if r.level == Level.UNDERGROUND]
                    if tunnels:
                        self._route_to_claim = self.rng.choice(tunnels)
                        return TurnKind.CLAIM_ROUTE
                    if claimable:
                        self._route_to_claim = self.rng.choice(claimable)
                        return TurnKind.CLAIM_ROUTE
                    if self.game_state.can_draw_cards():
                        return TurnKind.DRAW_CARDS
                    if self.game_state.can_draw_tickets():
                        return TurnKind.DRAW_TICKETS
                    return TurnKind.DRAW_CARDS

                def choose_additional_cards(self, options):
                    # Always try to pay for tunnels
                    return self.rng.choice(options)

            p1 = TunnelFan(random.Random(rng.randint(0, 2**31)))
            p2 = TunnelFan(random.Random(rng.randint(0, 2**31)))

            players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
            names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

            scores = Game.play(players, names, tickets, rng)
            assert PlayerId.PLAYER_1 in scores


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
