"""Full game tests with a random AI player."""

import pytest
import random
from typing import Dict, List, Optional

from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId, ALL as ALL_PLAYERS
from tchu.game.game import Game
from tchu.game.game_state import GameState
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.ticket import Ticket
from tchu.game.card import Card
from tchu.game.route import Route
from tchu.game.sorted_bag import SortedBag
from tchu.game import ch_map, constants


class RandomPlayer(Player):
    """
    A test player that makes random but valid choices.

    This simulates a complete player implementation for testing
    that the game loop works correctly.
    """

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.own_id: Optional[PlayerId] = None
        self.player_names: Dict[PlayerId, str] = {}
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets: Optional[SortedBag[Ticket]] = None
        self.messages: List[str] = []

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self.own_id = own_id
        self.player_names = player_names

    def receive_info(self, info: str) -> None:
        self.messages.append(info)

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self.game_state = new_state
        self.own_state = own_state

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        self.initial_tickets = tickets

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        """Keep 3-5 random tickets."""
        tickets = list(self.initial_tickets)
        keep_count = self.rng.randint(3, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep_count])

    def next_turn(self) -> TurnKind:
        """Choose a random valid action."""
        # Check what actions are available
        options: List[TurnKind] = []

        # Can always draw cards if there are cards available
        if self.game_state.can_draw_cards():
            options.append(TurnKind.DRAW_CARDS)

        # Can draw tickets if tickets available
        if self.game_state.can_draw_tickets():
            options.append(TurnKind.DRAW_TICKETS)

        # Can claim a route if we have cars and valid combinations
        claimable = self._get_claimable_routes()
        if claimable:
            options.append(TurnKind.CLAIM_ROUTE)

        if not options:
            # Fallback - should rarely happen
            return TurnKind.DRAW_CARDS

        return self.rng.choice(options)

    def _get_claimable_routes(self) -> List[Route]:
        """Get all routes this player can claim."""
        if self.own_state is None:
            return []

        claimable = []
        claimed = self.game_state.claimed_routes()
        claimed_route_ids = {r.id for r in claimed}

        for route in ch_map.routes():
            # Skip already claimed routes
            if route.id in claimed_route_ids:
                continue

            # Skip double-route-blocked routes (2-player rule)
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

            # Check if we can claim this route
            if self.own_state.can_claim_route(route):
                claimable.append(route)

        return claimable

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        """Keep 1-3 random tickets."""
        tickets = list(options)
        keep_count = self.rng.randint(1, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep_count])

    def draw_slot(self) -> int:
        """Choose a random card slot or deck."""
        # Include deck slot (-1) and face-up slots (0-4)
        return self.rng.choice([constants.DECK_SLOT] + constants.FACE_UP_CARD_SLOTS)

    def claimed_route(self) -> Route:
        """Return a random claimable route."""
        claimable = self._get_claimable_routes()
        return self.rng.choice(claimable)

    def initial_claim_cards(self) -> SortedBag[Card]:
        """Return a valid card combination for the chosen route."""
        route = self._last_claimed_route
        options = self.own_state.possible_claim_cards(route)
        return self.rng.choice(options)

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        """Choose random additional cards or abandon."""
        # 50% chance to abandon
        if self.rng.random() < 0.5:
            return SortedBag()
        return self.rng.choice(options)

    # Override claimed_route to track the choice for initial_claim_cards
    _last_claimed_route: Optional[Route] = None

    def claimed_route(self) -> Route:
        claimable = self._get_claimable_routes()
        route = self.rng.choice(claimable)
        self._last_claimed_route = route
        return route


class TestFullGame:
    """Test complete games from start to finish."""

    def test_game_completes(self):
        """Test that a game can be played to completion."""
        rng = random.Random(42)

        players = {
            PlayerId.PLAYER_1: RandomPlayer(random.Random(rng.randint(0, 10000))),
            PlayerId.PLAYER_2: RandomPlayer(random.Random(rng.randint(0, 10000))),
        }
        player_names = {
            PlayerId.PLAYER_1: "Alice",
            PlayerId.PLAYER_2: "Bob",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        # Play the game
        scores = Game.play(players, player_names, tickets, rng)

        # Verify scores are returned for both players
        assert PlayerId.PLAYER_1 in scores
        assert PlayerId.PLAYER_2 in scores

        # Scores should be integers
        assert isinstance(scores[PlayerId.PLAYER_1], int)
        assert isinstance(scores[PlayerId.PLAYER_2], int)

        print(f"\nGame completed!")
        print(f"  Alice: {scores[PlayerId.PLAYER_1]} points")
        print(f"  Bob: {scores[PlayerId.PLAYER_2]} points")

    def test_multiple_games(self):
        """Test that multiple games complete successfully."""
        for seed in range(10):
            rng = random.Random(seed)

            players = {
                PlayerId.PLAYER_1: RandomPlayer(random.Random(rng.randint(0, 10000))),
                PlayerId.PLAYER_2: RandomPlayer(random.Random(rng.randint(0, 10000))),
            }
            player_names = {
                PlayerId.PLAYER_1: "Player1",
                PlayerId.PLAYER_2: "Player2",
            }
            tickets = SortedBag.from_iterable(ch_map.tickets())

            scores = Game.play(players, player_names, tickets, rng)

            # Game should complete with valid scores
            assert PlayerId.PLAYER_1 in scores
            assert PlayerId.PLAYER_2 in scores

    def test_game_messages_received(self):
        """Test that players receive game messages."""
        rng = random.Random(123)

        p1 = RandomPlayer(random.Random(rng.randint(0, 10000)))
        p2 = RandomPlayer(random.Random(rng.randint(0, 10000)))

        players = {
            PlayerId.PLAYER_1: p1,
            PlayerId.PLAYER_2: p2,
        }
        player_names = {
            PlayerId.PLAYER_1: "Alice",
            PlayerId.PLAYER_2: "Bob",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        Game.play(players, player_names, tickets, rng)

        # Both players should have received messages
        assert len(p1.messages) > 0
        assert len(p2.messages) > 0

        # First message should be about who plays first
        assert "will play first" in p1.messages[0]

        # Should have winner announcement
        has_winner = any("wins" in msg or "Draw" in msg for msg in p1.messages)
        assert has_winner

    def test_game_state_valid_at_end(self):
        """Test that game state is valid when game ends."""
        rng = random.Random(456)

        p1 = RandomPlayer(random.Random(rng.randint(0, 10000)))
        p2 = RandomPlayer(random.Random(rng.randint(0, 10000)))

        players = {
            PlayerId.PLAYER_1: p1,
            PlayerId.PLAYER_2: p2,
        }
        player_names = {
            PlayerId.PLAYER_1: "Test1",
            PlayerId.PLAYER_2: "Test2",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        Game.play(players, player_names, tickets, rng)

        # Check final state
        assert p1.own_state is not None
        assert p2.own_state is not None

        # Players should have tickets
        assert p1.own_state.ticket_count >= 3  # Minimum kept initially
        assert p2.own_state.ticket_count >= 3

        # At least one player should have <= 2 cars (triggered end)
        assert p1.own_state.car_count() <= 2 or p2.own_state.car_count() <= 2

    def test_scores_reasonable(self):
        """Test that scores fall within reasonable ranges."""
        rng = random.Random(789)

        scores_list = []
        for _ in range(5):
            players = {
                PlayerId.PLAYER_1: RandomPlayer(random.Random(rng.randint(0, 10000))),
                PlayerId.PLAYER_2: RandomPlayer(random.Random(rng.randint(0, 10000))),
            }
            player_names = {
                PlayerId.PLAYER_1: "A",
                PlayerId.PLAYER_2: "B",
            }
            tickets = SortedBag.from_iterable(ch_map.tickets())

            scores = Game.play(players, player_names, tickets, rng)
            scores_list.append(scores)

        # Scores should be within reasonable range (can be negative due to tickets)
        for scores in scores_list:
            for pid in ALL_PLAYERS:
                # Extremely unlikely to be outside this range
                assert -100 < scores[pid] < 200

    def test_routes_claimed_correctly(self):
        """Test that claimed routes are tracked correctly."""
        rng = random.Random(101)

        p1 = RandomPlayer(random.Random(rng.randint(0, 10000)))
        p2 = RandomPlayer(random.Random(rng.randint(0, 10000)))

        players = {
            PlayerId.PLAYER_1: p1,
            PlayerId.PLAYER_2: p2,
        }
        player_names = {
            PlayerId.PLAYER_1: "X",
            PlayerId.PLAYER_2: "Y",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        Game.play(players, player_names, tickets, rng)

        # Get all claimed routes
        p1_routes = set(p1.own_state.routes)
        p2_routes = set(p2.own_state.routes)

        # Routes should not overlap
        assert p1_routes.isdisjoint(p2_routes)

        # All routes should be from the map
        all_map_routes = set(ch_map.routes())
        assert p1_routes.issubset(all_map_routes)
        assert p2_routes.issubset(all_map_routes)

        # Total claimed route length should match cars used
        p1_length = sum(r.length for r in p1_routes)
        p2_length = sum(r.length for r in p2_routes)

        assert constants.INITIAL_CAR_COUNT - p1_length == p1.own_state.car_count()
        assert constants.INITIAL_CAR_COUNT - p2_length == p2.own_state.car_count()


class TestGameEdgeCases:
    """Test edge cases in game play."""

    def test_game_with_aggressive_ticket_drawing(self):
        """Test a game where players draw lots of tickets."""

        class TicketHungryPlayer(RandomPlayer):
            def next_turn(self) -> TurnKind:
                if self.game_state.can_draw_tickets():
                    return TurnKind.DRAW_TICKETS
                return super().next_turn()

        rng = random.Random(202)

        players = {
            PlayerId.PLAYER_1: TicketHungryPlayer(random.Random(rng.randint(0, 10000))),
            PlayerId.PLAYER_2: TicketHungryPlayer(random.Random(rng.randint(0, 10000))),
        }
        player_names = {
            PlayerId.PLAYER_1: "TicketLover1",
            PlayerId.PLAYER_2: "TicketLover2",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        scores = Game.play(players, player_names, tickets, rng)

        # Game should complete
        assert PlayerId.PLAYER_1 in scores
        assert PlayerId.PLAYER_2 in scores

    def test_game_with_card_drawing_focus(self):
        """Test a game where players mostly draw cards."""

        class CardFocusedPlayer(RandomPlayer):
            def next_turn(self) -> TurnKind:
                if self.game_state.can_draw_cards():
                    # 80% chance to draw cards
                    if self.rng.random() < 0.8:
                        return TurnKind.DRAW_CARDS
                return super().next_turn()

        rng = random.Random(303)

        players = {
            PlayerId.PLAYER_1: CardFocusedPlayer(random.Random(rng.randint(0, 10000))),
            PlayerId.PLAYER_2: CardFocusedPlayer(random.Random(rng.randint(0, 10000))),
        }
        player_names = {
            PlayerId.PLAYER_1: "CardLover1",
            PlayerId.PLAYER_2: "CardLover2",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        scores = Game.play(players, player_names, tickets, rng)

        assert PlayerId.PLAYER_1 in scores

    def test_game_with_route_claiming_focus(self):
        """Test a game where players aggressively claim routes."""

        class RouteFocusedPlayer(RandomPlayer):
            def next_turn(self) -> TurnKind:
                claimable = self._get_claimable_routes()
                if claimable:
                    return TurnKind.CLAIM_ROUTE
                return super().next_turn()

        rng = random.Random(404)

        players = {
            PlayerId.PLAYER_1: RouteFocusedPlayer(random.Random(rng.randint(0, 10000))),
            PlayerId.PLAYER_2: RouteFocusedPlayer(random.Random(rng.randint(0, 10000))),
        }
        player_names = {
            PlayerId.PLAYER_1: "Builder1",
            PlayerId.PLAYER_2: "Builder2",
        }
        tickets = SortedBag.from_iterable(ch_map.tickets())

        scores = Game.play(players, player_names, tickets, rng)

        # Game should complete
        assert PlayerId.PLAYER_1 in scores

        # Players should have claimed some routes
        p1 = players[PlayerId.PLAYER_1]
        p2 = players[PlayerId.PLAYER_2]
        total_routes = len(p1.own_state.routes) + len(p2.own_state.routes)
        assert total_routes > 0


if __name__ == "__main__":
    # Run a quick test
    test = TestFullGame()
    test.test_game_completes()
    print("Test passed!")
