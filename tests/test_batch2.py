"""Tests for Batch 2: PlayerId, Deck, Route, Trip, Ticket."""

import pytest
import random
from tchu.game.player_id import PlayerId, ALL as ALL_PLAYERS, COUNT as PLAYER_COUNT
from tchu.game.deck import Deck
from tchu.game.route import Route, Level
from tchu.game.trip import Trip
from tchu.game.ticket import Ticket
from tchu.game.station import Station
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.sorted_bag import SortedBag


class TestPlayerId:
    """Test PlayerId enum."""

    def test_count(self):
        assert PLAYER_COUNT == 2

    def test_all_players(self):
        assert len(ALL_PLAYERS) == 2
        assert PlayerId.PLAYER_1 in ALL_PLAYERS
        assert PlayerId.PLAYER_2 in ALL_PLAYERS

    def test_next(self):
        assert PlayerId.PLAYER_1.next() == PlayerId.PLAYER_2
        assert PlayerId.PLAYER_2.next() == PlayerId.PLAYER_1

    def test_ordering(self):
        assert PlayerId.PLAYER_1 < PlayerId.PLAYER_2


class TestDeck:
    """Test Deck class."""

    def test_of_creates_shuffled_deck(self):
        cards = SortedBag.of("a", "b", "c", "d", "e")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        assert deck.size() == 5

    def test_empty_deck(self):
        deck = Deck.of(SortedBag(), random.Random())
        assert deck.is_empty()
        assert deck.size() == 0

    def test_top_card(self):
        cards = SortedBag.of("a", "b", "c")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        top = deck.top_card()
        assert top in ["a", "b", "c"]

    def test_top_card_empty_raises(self):
        deck = Deck.of(SortedBag(), random.Random())
        with pytest.raises(IndexError):
            deck.top_card()

    def test_without_top_card(self):
        cards = SortedBag.of("a", "b", "c")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        new_deck = deck.without_top_card()
        assert new_deck.size() == 2
        assert deck.size() == 3  # Original unchanged

    def test_top_cards(self):
        cards = SortedBag.of("a", "b", "c", "d")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        top2 = deck.top_cards(2)
        assert len(top2) == 2

    def test_top_cards_zero(self):
        cards = SortedBag.of("a", "b", "c")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        top0 = deck.top_cards(0)
        assert top0.is_empty()

    def test_top_cards_invalid_count(self):
        cards = SortedBag.of("a", "b")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        with pytest.raises(ValueError):
            deck.top_cards(3)
        with pytest.raises(ValueError):
            deck.top_cards(-1)

    def test_without_top_cards(self):
        cards = SortedBag.of("a", "b", "c", "d")
        rng = random.Random(42)
        deck = Deck.of(cards, rng)
        new_deck = deck.without_top_cards(2)
        assert new_deck.size() == 2


# Test fixtures for Route tests
@pytest.fixture
def stations():
    return {
        "A": Station(0, "Station A"),
        "B": Station(1, "Station B"),
        "C": Station(2, "Station C"),
    }


class TestRoute:
    """Test Route class."""

    def test_route_creation(self, stations):
        route = Route(
            id="A_B_1",
            station1=stations["A"],
            station2=stations["B"],
            length=3,
            level=Level.OVERGROUND,
            color=Color.BLUE,
        )
        assert route.id == "A_B_1"
        assert route.length == 3
        assert route.level == Level.OVERGROUND
        assert route.color == Color.BLUE

    def test_route_same_station_raises(self, stations):
        with pytest.raises(ValueError):
            Route("A_A", stations["A"], stations["A"], 2, Level.OVERGROUND, Color.RED)

    def test_route_invalid_length_raises(self, stations):
        with pytest.raises(ValueError):
            Route("A_B", stations["A"], stations["B"], 0, Level.OVERGROUND, Color.RED)
        with pytest.raises(ValueError):
            Route("A_B", stations["A"], stations["B"], 7, Level.OVERGROUND, Color.RED)

    def test_stations(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.OVERGROUND, Color.RED)
        assert route.stations() == [stations["A"], stations["B"]]

    def test_station_opposite(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.OVERGROUND, Color.RED)
        assert route.station_opposite(stations["A"]) == stations["B"]
        assert route.station_opposite(stations["B"]) == stations["A"]

    def test_station_opposite_invalid(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.OVERGROUND, Color.RED)
        with pytest.raises(ValueError):
            route.station_opposite(stations["C"])

    def test_claim_points(self, stations):
        for length in range(1, 7):
            route = Route(f"A_B_{length}", stations["A"], stations["B"], length, Level.OVERGROUND, Color.RED)
            expected = [1, 2, 4, 7, 10, 15][length - 1]
            assert route.claim_points() == expected


class TestRoutePossibleClaimCards:
    """Test Route.possible_claim_cards() method."""

    @pytest.fixture
    def stations(self):
        return {
            "A": Station(0, "A"),
            "B": Station(1, "B"),
        }

    def test_surface_colored_route(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 3, Level.OVERGROUND, Color.BLUE)
        options = route.possible_claim_cards()

        # Should have exactly one option: 3 blue cards
        assert len(options) == 1
        assert options[0] == SortedBag.of_count(3, Card.BLUE)

    def test_surface_neutral_route(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.OVERGROUND, None)
        options = route.possible_claim_cards()

        # Should have 8 options (one for each color)
        assert len(options) == 8
        for card in [Card.BLACK, Card.BLUE, Card.GREEN, Card.ORANGE, Card.RED, Card.VIOLET, Card.WHITE, Card.YELLOW]:
            assert SortedBag.of_count(2, card) in options

    def test_tunnel_colored_route(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        options = route.possible_claim_cards()

        # Should have 3 options: 2 red, 1 red + 1 loco, 2 loco
        assert len(options) == 3
        assert SortedBag.of_count(2, Card.RED) in options
        assert SortedBag.of(Card.RED, Card.LOCOMOTIVE) in options
        assert SortedBag.of_count(2, Card.LOCOMOTIVE) in options

    def test_tunnel_neutral_route(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, None)
        options = route.possible_claim_cards()

        # 0 loco: 8 options (each color)
        # 1 loco: 8 options (1 of each color + 1 loco)
        # 2 loco: 1 option (2 locomotives)
        # Total: 17 options
        assert len(options) == 17

        # Check some specific options
        assert SortedBag.of_count(2, Card.BLACK) in options
        assert SortedBag.of(Card.BLACK, Card.LOCOMOTIVE) in options
        assert SortedBag.of_count(2, Card.LOCOMOTIVE) in options


class TestRouteAdditionalClaimCards:
    """Test Route.additional_claim_cards_count() method."""

    @pytest.fixture
    def stations(self):
        return {
            "A": Station(0, "A"),
            "B": Station(1, "B"),
        }

    def test_surface_route_raises(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.OVERGROUND, Color.RED)
        with pytest.raises(ValueError):
            route.additional_claim_cards_count(SortedBag.of(Card.RED, Card.RED), SortedBag())

    def test_no_matching_cards(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of_count(2, Card.RED)
        drawn = SortedBag.of(Card.BLUE, Card.GREEN, Card.BLACK)
        assert route.additional_claim_cards_count(claim, drawn) == 0

    def test_all_matching_color(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of_count(2, Card.RED)
        drawn = SortedBag.of_count(3, Card.RED)
        assert route.additional_claim_cards_count(claim, drawn) == 3

    def test_all_locomotives(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of_count(2, Card.RED)
        drawn = SortedBag.of_count(3, Card.LOCOMOTIVE)
        assert route.additional_claim_cards_count(claim, drawn) == 3

    def test_mixed_matching(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of_count(2, Card.RED)
        drawn = SortedBag.of(Card.RED, Card.LOCOMOTIVE, Card.BLUE)
        assert route.additional_claim_cards_count(claim, drawn) == 2

    def test_claiming_with_locomotives(self, stations):
        route = Route("A_B", stations["A"], stations["B"], 2, Level.UNDERGROUND, Color.RED)
        claim = SortedBag.of(Card.RED, Card.LOCOMOTIVE)
        drawn = SortedBag.of(Card.RED, Card.BLUE, Card.GREEN)
        # Only RED matches (locomotive in claim doesn't affect matching)
        assert route.additional_claim_cards_count(claim, drawn) == 1


class TestTrip:
    """Test Trip class."""

    @pytest.fixture
    def stations(self):
        return {
            "A": Station(0, "A"),
            "B": Station(1, "B"),
            "C": Station(2, "C"),
        }

    def test_trip_creation(self, stations):
        trip = Trip(stations["A"], stations["B"], 10)
        assert trip.from_station == stations["A"]
        assert trip.to_station == stations["B"]
        assert trip.points == 10

    def test_trip_invalid_points(self, stations):
        with pytest.raises(ValueError):
            Trip(stations["A"], stations["B"], 0)
        with pytest.raises(ValueError):
            Trip(stations["A"], stations["B"], -5)

    def test_trip_all(self, stations):
        from_list = [stations["A"], stations["B"]]
        to_list = [stations["C"]]
        trips = Trip.all(from_list, to_list, 5)
        assert len(trips) == 2
        assert Trip(stations["A"], stations["C"], 5) in trips
        assert Trip(stations["B"], stations["C"], 5) in trips

    def test_trip_points_connected(self, stations):
        trip = Trip(stations["A"], stations["B"], 10)

        class Connected:
            def connected(self, s1, s2):
                return True

        assert trip.trip_points(Connected()) == 10

    def test_trip_points_not_connected(self, stations):
        trip = Trip(stations["A"], stations["B"], 10)

        class NotConnected:
            def connected(self, s1, s2):
                return False

        assert trip.trip_points(NotConnected()) == -10


class TestTicket:
    """Test Ticket class."""

    @pytest.fixture
    def stations(self):
        return {
            "A": Station(0, "CityA"),
            "B": Station(1, "CityB"),
            "C": Station(2, "CityC"),
        }

    def test_single_trip_ticket(self, stations):
        ticket = Ticket.single(stations["A"], stations["B"], 10)
        assert len(ticket.trips) == 1
        assert "CityA - CityB (10)" in ticket.text

    def test_multi_trip_ticket(self, stations):
        trips = [
            Trip(stations["A"], stations["B"], 10),
            Trip(stations["A"], stations["C"], 15),
        ]
        ticket = Ticket.create(trips)
        assert len(ticket.trips) == 2
        assert "CityA" in ticket.text
        assert "{" in ticket.text  # Multi-destination format

    def test_empty_ticket_raises(self, stations):
        with pytest.raises(ValueError):
            Ticket.create([])

    def test_different_origins_allowed(self, stations):
        """Multiple origins are allowed for country-to-country tickets."""
        trips = [
            Trip(stations["A"], stations["C"], 10),
            Trip(stations["B"], stations["C"], 15),  # Different origin - now allowed
        ]
        ticket = Ticket.create(trips)
        assert len(ticket.trips) == 2

    def test_ticket_points_one_connected(self, stations):
        trips = [
            Trip(stations["A"], stations["B"], 10),
            Trip(stations["A"], stations["C"], 15),
        ]
        ticket = Ticket.create(trips)

        class PartialConnected:
            def connected(self, s1, s2):
                # Only A-B is connected
                return (s1.id, s2.id) == (0, 1)

        # Should get 10 (connected) rather than -15 (not connected)
        assert ticket.points(PartialConnected()) == 10

    def test_ticket_points_none_connected(self, stations):
        trips = [
            Trip(stations["A"], stations["B"], 10),
            Trip(stations["A"], stations["C"], 15),
        ]
        ticket = Ticket.create(trips)

        class NotConnected:
            def connected(self, s1, s2):
                return False

        # Should get -10 (least negative)
        assert ticket.points(NotConnected()) == -10

    def test_ticket_ordering(self, stations):
        t1 = Ticket.single(stations["A"], stations["B"], 10)
        t2 = Ticket.single(stations["B"], stations["C"], 5)
        # CityA < CityB alphabetically
        assert t1 < t2

    def test_ticket_hashable(self, stations):
        t1 = Ticket.single(stations["A"], stations["B"], 10)
        t2 = Ticket.single(stations["A"], stations["B"], 10)
        assert hash(t1) == hash(t2)
        assert t1 == t2
