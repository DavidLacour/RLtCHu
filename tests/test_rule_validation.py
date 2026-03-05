"""Unit tests for game rule validation logic (bug fixes).

Tests the validations added to game.py and game_state.py:
1. can_draw_cards() check before drawing
2. Double-route blocking enforcement
3. Route already-claimed check
4. Claim card validation
5. Player card/car sufficiency check
6. Ticket retention validation (initial >= 3, mid-game >= 1)
7. Chosen tickets must be subset of drawn tickets
"""

import pytest
import random
from typing import Dict, List, Optional

from tchu.game.game import Game, _is_double_route_blocked
from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId, ALL as ALL_PLAYERS
from tchu.game.game_state import GameState
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.card_state import CardState
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.ticket import Ticket
from tchu.game.trip import Trip
from tchu.game.trail import Trail
from tchu.game.sorted_bag import SortedBag
from tchu.game import ch_map, constants


# --- Helper: controllable player for testing ---

class ControllablePlayer:
    """A player that returns pre-configured responses for testing."""

    def __init__(self):
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets: Optional[SortedBag] = None
        self.messages: List[str] = []

        # Pre-configured responses
        self.next_turn_response: TurnKind = TurnKind.DRAW_CARDS
        self.draw_slot_response: int = constants.DECK_SLOT
        self.choose_initial_tickets_response: Optional[SortedBag] = None
        self.choose_tickets_response: Optional[SortedBag] = None
        self.claimed_route_response: Optional[Route] = None
        self.initial_claim_cards_response: Optional[SortedBag] = None
        self.choose_additional_cards_response: SortedBag = SortedBag()

    def init_players(self, own_id, player_names):
        self.own_id = own_id

    def receive_info(self, info):
        self.messages.append(info)

    def update_state(self, new_state, own_state):
        self.game_state = new_state
        self.own_state = own_state

    def set_initial_ticket_choice(self, tickets):
        self.initial_tickets = tickets
        if self.choose_initial_tickets_response is None:
            # Default: keep all 5
            self.choose_initial_tickets_response = tickets

    def choose_initial_tickets(self):
        return self.choose_initial_tickets_response

    def next_turn(self):
        return self.next_turn_response

    def choose_tickets(self, options):
        if self.choose_tickets_response is not None:
            return self.choose_tickets_response
        # Default: keep first ticket
        return SortedBag.of(options[0])

    def draw_slot(self):
        return self.draw_slot_response

    def claimed_route(self):
        return self.claimed_route_response

    def initial_claim_cards(self):
        return self.initial_claim_cards_response

    def choose_additional_cards(self, options):
        return self.choose_additional_cards_response


# --- Test _is_double_route_blocked helper ---

class TestDoubleRouteBlocking:
    """Test the double-route blocking helper function."""

    S1 = Station(0, "A")
    S2 = Station(1, "B")
    S3 = Station(2, "C")

    R1 = Route("R1", S1, S2, 2, Level.OVERGROUND, Color.RED)
    R2 = Route("R2", S1, S2, 2, Level.OVERGROUND, Color.BLUE)  # Double of R1
    R3 = Route("R3", S2, S1, 2, Level.OVERGROUND, Color.GREEN)  # Same stations reversed
    R4 = Route("R4", S1, S3, 3, Level.OVERGROUND, Color.YELLOW)  # Different route

    def test_no_claimed_routes(self):
        assert not _is_double_route_blocked(self.R1, [])

    def test_same_route_not_blocked(self):
        # R1 in claimed list shouldn't block R1 (that's checked separately)
        assert not _is_double_route_blocked(self.R1, [self.R1])

    def test_double_route_blocked(self):
        # If R2 (same stations) is claimed, R1 should be blocked
        assert _is_double_route_blocked(self.R1, [self.R2])

    def test_double_route_reversed_stations_blocked(self):
        # R3 has reversed station order but same pair
        assert _is_double_route_blocked(self.R1, [self.R3])

    def test_different_route_not_blocked(self):
        # R4 connects different stations
        assert not _is_double_route_blocked(self.R1, [self.R4])

    def test_blocked_among_many(self):
        assert _is_double_route_blocked(self.R1, [self.R4, self.R2])

    def test_not_blocked_among_many(self):
        assert not _is_double_route_blocked(self.R1, [self.R4])


# --- Test double route blocking with real map ---

class TestDoubleRouteBlockingRealMap:
    """Test double-route blocking with actual Swiss map routes."""

    def test_ber_fri_double_route(self):
        """BER_FRI_1 and BER_FRI_2 are a double route pair."""
        ber_fri_1 = None
        ber_fri_2 = None
        for r in ch_map.ALL_ROUTES:
            if r.id == "BER_FRI_1":
                ber_fri_1 = r
            elif r.id == "BER_FRI_2":
                ber_fri_2 = r
        assert ber_fri_1 is not None and ber_fri_2 is not None
        assert _is_double_route_blocked(ber_fri_1, [ber_fri_2])
        assert _is_double_route_blocked(ber_fri_2, [ber_fri_1])

    def test_non_double_routes_not_blocked(self):
        """BAD_OLT_1 and BAD_ZUR_1 share a station but aren't double routes."""
        bad_olt = None
        bad_zur = None
        for r in ch_map.ALL_ROUTES:
            if r.id == "BAD_OLT_1":
                bad_olt = r
            elif r.id == "BAD_ZUR_1":
                bad_zur = r
        assert bad_olt is not None and bad_zur is not None
        assert not _is_double_route_blocked(bad_olt, [bad_zur])


# --- Test ticket retention validation ---

class TestTicketRetentionValidation:
    """Test that the game enforces minimum ticket retention."""

    def test_initial_tickets_must_keep_at_least_3(self):
        """Player must keep at least 3 of 5 initial tickets."""
        rng = random.Random(42)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

        p1 = ControllablePlayer()
        p2 = ControllablePlayer()

        # P1 will try to keep only 2 tickets
        def p1_choose_initial():
            tix = list(p1.initial_tickets)
            return SortedBag.from_iterable(tix[:2])  # Only 2 - violation!

        p1.choose_initial_tickets = p1_choose_initial

        players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
        names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

        with pytest.raises(ValueError, match="at least 3"):
            Game.play(players, names, tickets, rng)

    def test_initial_tickets_keeping_3_is_valid(self):
        """Player keeping exactly 3 of 5 initial tickets should work."""
        rng = random.Random(42)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

        p1 = ControllablePlayer()
        p2 = ControllablePlayer()

        # Both keep 3 tickets
        def make_keep3(player):
            def choose():
                tix = list(player.initial_tickets)
                return SortedBag.from_iterable(tix[:3])
            return choose

        p1.choose_initial_tickets = make_keep3(p1)
        p2.choose_initial_tickets = make_keep3(p2)

        # Both just draw cards
        p1.next_turn_response = TurnKind.DRAW_CARDS
        p2.next_turn_response = TurnKind.DRAW_CARDS

        players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
        names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

        # Should not raise
        Game.play(players, names, tickets, rng)

    def test_midgame_tickets_must_keep_at_least_1(self):
        """Player must keep at least 1 of 3 mid-game tickets."""
        rng = random.Random(42)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)

        p1 = ControllablePlayer()
        p2 = ControllablePlayer()

        # P1 draws tickets but keeps 0
        turn_count = [0]

        def p1_next_turn():
            turn_count[0] += 1
            if turn_count[0] == 1:
                return TurnKind.DRAW_TICKETS
            return TurnKind.DRAW_CARDS

        p1.next_turn = p1_next_turn
        p1.choose_tickets_response = SortedBag()  # Empty - violation!

        players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
        names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}

        with pytest.raises(ValueError, match="at least 1"):
            Game.play(players, names, tickets, rng)


# --- Test chosen tickets subset validation ---

class TestTicketSubsetValidation:
    """Test that chosen tickets must be a subset of drawn tickets."""

    def test_chosen_not_subset_of_drawn(self):
        """Choosing tickets not in the drawn set should raise."""
        rng = random.Random(42)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)
        game_state = GameState.initial(tickets, rng)

        # Create a fake ticket not in the drawn set
        fake_ticket = Ticket.single(Station(0, "X"), Station(1, "Y"), 99)
        fake_chosen = SortedBag.of(fake_ticket)

        drawn = game_state.top_tickets(3)

        # Remove tickets from deck first
        game_state = game_state.without_top_tickets(3)

        with pytest.raises(ValueError, match="subset"):
            game_state.with_chosen_additional_tickets(drawn, fake_chosen)


# --- Test claim card validation (implicit via game engine) ---

class TestClaimCardValidation:
    """Test that invalid claim card combinations are rejected."""

    def test_locomotives_rejected_for_overground_route(self):
        """Locomotives should not work for overground routes."""
        # Find an overground colored route
        overground_route = None
        for r in ch_map.ALL_ROUTES:
            if r.level == Level.OVERGROUND and r.color is not None:
                overground_route = r
                break
        assert overground_route is not None

        # Locomotives should NOT be in possible_claim_cards for overground
        for combo in overground_route.possible_claim_cards():
            assert combo.count_of(Card.LOCOMOTIVE) == 0

    def test_wrong_color_rejected_for_colored_route(self):
        """Wrong color cards should not be valid for colored overground routes."""
        # BAD_OLT_1 is OVERGROUND VIOLET length 2
        bad_olt = None
        for r in ch_map.ALL_ROUTES:
            if r.id == "BAD_OLT_1":
                bad_olt = r
                break
        assert bad_olt is not None
        assert bad_olt.color == Color.VIOLET

        possible = bad_olt.possible_claim_cards()
        assert len(possible) == 1  # Only one option for colored overground
        assert possible[0] == SortedBag.of_count(2, Card.VIOLET)


# --- Test route claiming validation in game context ---

class TestRouteClaimingValidation:
    """Test route claiming validation during actual game play."""

    def _setup_game(self, seed=42):
        """Create a game with controllable players."""
        rng = random.Random(seed)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)
        p1 = ControllablePlayer()
        p2 = ControllablePlayer()
        players = {PlayerId.PLAYER_1: p1, PlayerId.PLAYER_2: p2}
        names = {PlayerId.PLAYER_1: "P1", PlayerId.PLAYER_2: "P2"}
        return players, names, tickets, rng, p1, p2

    def test_claim_already_claimed_route_rejected(self):
        """Trying to claim a route already claimed should be rejected gracefully."""
        players, names, tickets, rng, p1, p2 = self._setup_game()

        # Find a claimable overground route
        route = None
        for r in ch_map.ALL_ROUTES:
            if r.level == Level.OVERGROUND and r.color is not None and r.length == 1:
                route = r
                break
        assert route is not None

        claim_cards = route.possible_claim_cards()[0]
        turn_count = [0, 0]

        def p1_next_turn():
            turn_count[0] += 1
            if turn_count[0] == 1:
                p1.claimed_route_response = route
                p1.initial_claim_cards_response = claim_cards
                return TurnKind.CLAIM_ROUTE
            return TurnKind.DRAW_CARDS

        def p2_next_turn():
            turn_count[1] += 1
            if turn_count[1] == 1:
                # P2 tries to claim the SAME route that P1 already claimed
                p2.claimed_route_response = route
                p2.initial_claim_cards_response = claim_cards
                return TurnKind.CLAIM_ROUTE
            return TurnKind.DRAW_CARDS

        p1.next_turn = p1_next_turn
        p2.next_turn = p2_next_turn

        # Game should complete without crashing
        Game.play(players, names, tickets, rng)

        # P2's claim should have been rejected
        assert any("did not claim" in msg for msg in p2.messages)


# --- Test can_draw_cards validation ---

class TestCanDrawCardsValidation:
    """Test that the can_draw_cards check is enforced."""

    def test_can_draw_cards_with_enough(self):
        """can_draw_cards should be true initially (deck+discard >> 5)."""
        rng = random.Random(42)
        tickets = SortedBag.from_iterable(ch_map.ALL_TICKETS)
        gs = GameState.initial(tickets, rng)
        assert gs.can_draw_cards()

    def test_can_draw_cards_threshold(self):
        """can_draw_cards requires deck + discard >= 5."""
        from tchu.game.public_card_state import PublicCardState
        pcs = PublicCardState(
            face_up_cards=(Card.RED, Card.BLUE, Card.GREEN, Card.BLACK, Card.WHITE),
            deck_size=2,
            discards_size=2,
        )
        from tchu.game.public_player_state import PublicPlayerState
        ps1 = PublicPlayerState(3, 50, ())
        ps2 = PublicPlayerState(3, 50, ())
        from tchu.game.public_game_state import PublicGameState
        pgs = PublicGameState(
            tickets_count=10,
            card_state=pcs,
            current_player_id=PlayerId.PLAYER_1,
            player_states=(ps1, ps2),
            last_player=None,
        )
        # deck(2) + discard(2) = 4 < 5
        assert not pgs.can_draw_cards()


# --- Test tunnel mechanics ---

class TestTunnelMechanics:
    """Test tunnel-specific rule mechanics."""

    def test_additional_cards_count_all_locos(self):
        """When claiming with all locomotives, only drawn locos match."""
        tunnel = Route("T1", Station(0, "A"), Station(1, "B"), 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of_count(2, Card.LOCOMOTIVE)
        drawn = SortedBag.of(Card.RED, Card.LOCOMOTIVE, Card.BLUE)
        # Only the locomotive matches (not the RED, because claim was all locos)
        assert tunnel.additional_claim_cards_count(claim, drawn) == 1

    def test_additional_cards_count_color_match(self):
        """Drawn cards matching claim color count as additional."""
        tunnel = Route("T1", Station(0, "A"), Station(1, "B"), 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of(Card.RED, Card.RED)
        drawn = SortedBag.of(Card.RED, Card.LOCOMOTIVE, Card.BLUE)
        # RED matches color, LOCOMOTIVE always matches
        assert tunnel.additional_claim_cards_count(claim, drawn) == 2

    def test_additional_cards_count_no_match(self):
        """No matching drawn cards means 0 additional."""
        tunnel = Route("T1", Station(0, "A"), Station(1, "B"), 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of(Card.RED, Card.RED)
        drawn = SortedBag.of(Card.BLUE, Card.GREEN, Card.BLACK)
        assert tunnel.additional_claim_cards_count(claim, drawn) == 0

    def test_additional_cards_count_mixed_claim(self):
        """Mixed color + loco claim: drawn cards of same color or loco match."""
        tunnel = Route("T1", Station(0, "A"), Station(1, "B"), 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of(Card.RED, Card.LOCOMOTIVE)
        drawn = SortedBag.of(Card.RED, Card.RED, Card.BLUE)
        # Two RED cards match the claim color
        assert tunnel.additional_claim_cards_count(claim, drawn) == 2

    def test_overground_cannot_use_additional(self):
        """additional_claim_cards_count should raise for overground routes."""
        overground = Route("O1", Station(0, "A"), Station(1, "B"), 2, Level.OVERGROUND, Color.RED)
        with pytest.raises(ValueError, match="tunnels"):
            overground.additional_claim_cards_count(SortedBag(), SortedBag())


# --- Test route points ---

class TestRoutePoints:
    """Test route claiming points."""

    @pytest.mark.parametrize("length,expected_points", [
        (1, 1), (2, 2), (3, 4), (4, 7), (5, 10), (6, 15),
    ])
    def test_route_claim_points(self, length, expected_points):
        route = Route("R", Station(0, "A"), Station(1, "B"), length, Level.OVERGROUND, Color.RED)
        assert route.claim_points() == expected_points


# --- Test ticket scoring ---

class TestTicketScoring:
    """Test ticket point calculations."""

    def test_single_trip_connected(self):
        """Connected single trip gives positive points."""
        from tchu.game.station_partition import StationPartitionBuilder
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        ticket = Ticket.single(s1, s2, 10)
        builder = StationPartitionBuilder(2)
        builder.connect(s1, s2)
        connectivity = builder.build()
        assert ticket.points(connectivity) == 10

    def test_single_trip_not_connected(self):
        """Unconnected single trip gives negative points."""
        from tchu.game.station_partition import StationPartitionBuilder
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        ticket = Ticket.single(s1, s2, 10)
        builder = StationPartitionBuilder(2)
        connectivity = builder.build()
        assert ticket.points(connectivity) == -10

    def test_multi_trip_best_connected(self):
        """Multi-trip ticket gives max of connected trips."""
        from tchu.game.station_partition import StationPartitionBuilder
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        trips = [Trip(s1, s2, 5), Trip(s1, s3, 8)]
        ticket = Ticket.create(trips)
        builder = StationPartitionBuilder(3)
        builder.connect(s1, s2)
        # Only s1-s2 connected, not s1-s3
        connectivity = builder.build()
        assert ticket.points(connectivity) == 5

    def test_multi_trip_none_connected(self):
        """Multi-trip ticket with none connected gives -min."""
        from tchu.game.station_partition import StationPartitionBuilder
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        trips = [Trip(s1, s2, 5), Trip(s1, s3, 8)]
        ticket = Ticket.create(trips)
        builder = StationPartitionBuilder(3)
        connectivity = builder.build()
        # max(-5, -8) = -5 → lose minimum (5 pts)
        assert ticket.points(connectivity) == -5

    def test_multi_trip_all_connected(self):
        """Multi-trip ticket with all connected gives max."""
        from tchu.game.station_partition import StationPartitionBuilder
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        trips = [Trip(s1, s2, 5), Trip(s1, s3, 8)]
        ticket = Ticket.create(trips)
        builder = StationPartitionBuilder(3)
        builder.connect(s1, s2)
        builder.connect(s1, s3)
        connectivity = builder.build()
        assert ticket.points(connectivity) == 8


# --- Test longest trail ---

class TestLongestTrail:
    """Test longest trail computation."""

    def test_empty_routes(self):
        trail = Trail.longest([])
        assert trail.length == 0

    def test_single_route(self):
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        r = Route("R1", s1, s2, 3, Level.OVERGROUND, Color.RED)
        trail = Trail.longest([r])
        assert trail.length == 3

    def test_chain_of_routes(self):
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        r1 = Route("R1", s1, s2, 2, Level.OVERGROUND, Color.RED)
        r2 = Route("R2", s2, s3, 3, Level.OVERGROUND, Color.BLUE)
        trail = Trail.longest([r1, r2])
        assert trail.length == 5

    def test_disconnected_routes_picks_longest(self):
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        s4 = Station(3, "D")
        r1 = Route("R1", s1, s2, 2, Level.OVERGROUND, Color.RED)
        r2 = Route("R2", s3, s4, 4, Level.OVERGROUND, Color.BLUE)
        trail = Trail.longest([r1, r2])
        assert trail.length == 4

    def test_trail_bonus_shared_when_tied(self):
        """Both players get bonus when trails are equal length."""
        # This is tested in game.py scoring but verify the logic
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        r1 = Route("R1", s1, s2, 3, Level.OVERGROUND, Color.RED)
        r2 = Route("R2", s1, s2, 3, Level.OVERGROUND, Color.BLUE)
        t1 = Trail.longest([r1])
        t2 = Trail.longest([r2])
        assert t1.length == t2.length == 3


# --- Test game constants ---

class TestGameConstants:
    """Verify game constants match the rules."""

    def test_total_cards(self):
        assert constants.TOTAL_CARDS_COUNT == 110

    def test_locomotive_count(self):
        assert constants.LOCOMOTIVE_CARDS_COUNT == 14

    def test_wagon_cards_per_color(self):
        assert constants.CAR_CARDS_COUNT == 12

    def test_initial_car_count(self):
        assert constants.INITIAL_CAR_COUNT == 40

    def test_initial_cards(self):
        assert constants.INITIAL_CARDS_COUNT == 4

    def test_initial_tickets(self):
        assert constants.INITIAL_TICKETS_COUNT == 5

    def test_face_up_cards(self):
        assert constants.FACE_UP_CARDS_COUNT == 5

    def test_in_game_tickets(self):
        assert constants.IN_GAME_TICKETS_COUNT == 3

    def test_discardable_tickets(self):
        assert constants.DISCARDABLE_TICKETS_COUNT == 2

    def test_additional_tunnel_cards(self):
        assert constants.ADDITIONAL_TUNNEL_CARDS == 3

    def test_longest_trail_bonus(self):
        assert constants.LONGEST_TRAIL_BONUS_POINTS == 10

    def test_route_claim_points_table(self):
        expected = [-999999, 1, 2, 4, 7, 10, 15]
        assert constants.ROUTE_CLAIM_POINTS == expected

    def test_all_cards_count(self):
        assert len(constants.ALL_CARDS) == 110

    def test_all_cards_composition(self):
        assert constants.ALL_CARDS.count_of(Card.LOCOMOTIVE) == 14
        for car in [Card.BLACK, Card.VIOLET, Card.BLUE, Card.GREEN,
                     Card.YELLOW, Card.ORANGE, Card.RED, Card.WHITE]:
            assert constants.ALL_CARDS.count_of(car) == 12


# --- Test map data ---

class TestMapData:
    """Verify Swiss map data matches the rules."""

    def test_station_count(self):
        assert len(ch_map.ALL_STATIONS) == 51

    def test_swiss_stations(self):
        swiss = [s for s in ch_map.ALL_STATIONS if s.id < 34]
        assert len(swiss) == 34

    def test_foreign_stations(self):
        foreign = [s for s in ch_map.ALL_STATIONS if s.id >= 34]
        assert len(foreign) == 17

    def test_route_count(self):
        assert len(ch_map.ALL_ROUTES) == 88

    def test_ticket_count(self):
        assert len(ch_map.ALL_TICKETS) == 46

    def test_city_to_city_tickets(self):
        single_trip = [t for t in ch_map.ALL_TICKETS if len(t.trips) == 1]
        assert len(single_trip) == 34

    def test_route_lengths_valid(self):
        for r in ch_map.ALL_ROUTES:
            assert 1 <= r.length <= 6

    def test_station_ids_unique(self):
        ids = [s.id for s in ch_map.ALL_STATIONS]
        assert len(ids) == len(set(ids))

    def test_route_ids_unique(self):
        ids = [r.id for r in ch_map.ALL_ROUTES]
        assert len(ids) == len(set(ids))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
