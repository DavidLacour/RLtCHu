"""Tests for the Route class - ported from Java RouteTest.java"""

import pytest
import random
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021

COLORS = list(Color)
CAR_CARDS = [Card.BLACK, Card.VIOLET, Card.BLUE, Card.GREEN,
             Card.YELLOW, Card.ORANGE, Card.RED, Card.WHITE]


class TestRoute:
    """Tests for the Route class."""

    def test_route_constructor_fails_when_both_stations_are_equal(self):
        """Test that route fails when station1 == station2."""
        s = Station(0, "Lausanne")
        with pytest.raises(ValueError):
            Route("id", s, s, 1, Level.OVERGROUND, Color.BLACK)

    def test_route_constructor_fails_when_length_is_invalid(self):
        """Test that route fails with invalid length (< 1 or > 6)."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        with pytest.raises(ValueError):
            Route("id", s1, s2, 0, Level.OVERGROUND, Color.BLACK)
        with pytest.raises(ValueError):
            Route("id", s1, s2, 7, Level.OVERGROUND, Color.BLACK)

    def test_route_constructor_fails_when_id_is_none(self):
        """Test that route fails when id is None."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        with pytest.raises(TypeError):
            Route(None, s1, s2, 1, Level.OVERGROUND, Color.BLACK)

    def test_route_constructor_fails_when_one_station_is_none(self):
        """Test that route fails when a station is None."""
        s = Station(0, "EPFL")
        with pytest.raises(TypeError):
            Route("id", None, s, 1, Level.OVERGROUND, Color.BLACK)
        with pytest.raises(TypeError):
            Route("id", s, None, 1, Level.OVERGROUND, Color.BLACK)

    def test_route_constructor_fails_when_level_is_none(self):
        """Test that route fails when level is None."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        with pytest.raises(TypeError):
            Route("id", s1, s2, 1, None, Color.BLACK)

    def test_route_id_returns_id(self):
        """Test that id property returns the route ID."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        routes = [
            Route(f"id{i}", s1, s2, 1, Level.OVERGROUND, Color.BLACK)
            for i in range(100)
        ]
        for i, route in enumerate(routes):
            assert route.id == f"id{i}"

    def test_route_station1_and_2_return_station1_and_2(self):
        """Test that station1 and station2 return the correct stations."""
        rng = random.Random(RANDOM_SEED)
        stations = [Station(i, f"Station {i}") for i in range(100)]
        routes = []
        for i in range(len(stations)):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            length = 1 + rng.randint(0, 5)
            routes.append(Route(f"r{i}", s1, s2, length, Level.OVERGROUND, Color.RED))

        for i, route in enumerate(routes):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            assert route.station1 == s1
            assert route.station2 == s2

    def test_route_length_returns_length(self):
        """Test that length property returns the route length."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            route = Route("id", s1, s2, length, Level.OVERGROUND, Color.BLACK)
            assert route.length == length

    def test_route_level_returns_level(self):
        """Test that level property returns the route level."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        ro = Route("id", s1, s2, 1, Level.OVERGROUND, Color.BLACK)
        ru = Route("id", s1, s2, 1, Level.UNDERGROUND, Color.BLACK)
        assert ro.level == Level.OVERGROUND
        assert ru.level == Level.UNDERGROUND

    def test_route_color_returns_color(self):
        """Test that color property returns the route color."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for color in COLORS:
            route = Route("id", s1, s2, 1, Level.OVERGROUND, color)
            assert route.color == color
        # Test neutral route (None color)
        route = Route("id", s1, s2, 1, Level.OVERGROUND, None)
        assert route.color is None

    def test_route_stations_returns_stations(self):
        """Test that stations() returns both stations as a list."""
        rng = random.Random(RANDOM_SEED)
        stations = [Station(i, f"Station {i}") for i in range(100)]
        routes = []
        for i in range(len(stations)):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            length = 1 + rng.randint(0, 5)
            routes.append(Route(f"r{i}", s1, s2, length, Level.OVERGROUND, Color.RED))

        for i, route in enumerate(routes):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            assert route.stations() == [s1, s2]

    def test_route_station_opposite_fails_with_invalid_station(self):
        """Test that station_opposite fails with non-member station."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        s3 = Station(2, "Geneva")
        route = Route("id", s1, s2, 1, Level.OVERGROUND, Color.RED)
        with pytest.raises(ValueError):
            route.station_opposite(s3)

    def test_route_station_opposite_returns_opposite_station(self):
        """Test that station_opposite returns the correct station."""
        rng = random.Random(RANDOM_SEED)
        stations = [Station(i, f"Station {i}") for i in range(100)]
        routes = []
        for i in range(len(stations)):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            length = 1 + rng.randint(0, 5)
            routes.append(Route(f"r{i}", s1, s2, length, Level.OVERGROUND, Color.RED))

        for i, route in enumerate(routes):
            s1 = stations[i]
            s2 = stations[(i + 1) % 100]
            assert route.station_opposite(s2) == s1
            assert route.station_opposite(s1) == s2

    def test_route_possible_claim_cards_works_for_overground_colored_route(self):
        """Test possible_claim_cards for overground colored routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for i, color in enumerate(COLORS):
            card = CAR_CARDS[i]
            for length in range(1, 7):
                route = Route("id", s1, s2, length, Level.OVERGROUND, color)
                expected = [SortedBag.of({card: length})]
                assert route.possible_claim_cards() == expected

    def test_route_possible_claim_cards_works_on_overground_neutral_route(self):
        """Test possible_claim_cards for overground neutral routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            route = Route("id", s1, s2, length, Level.OVERGROUND, None)
            expected = [SortedBag.of({card: length}) for card in CAR_CARDS]
            assert route.possible_claim_cards() == expected

    def test_route_possible_claim_cards_works_on_underground_colored_route(self):
        """Test possible_claim_cards for underground colored routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for i, color in enumerate(COLORS):
            card = CAR_CARDS[i]
            for length in range(1, 7):
                route = Route("id", s1, s2, length, Level.UNDERGROUND, color)
                expected = []
                for locomotives in range(length + 1):
                    cars = length - locomotives
                    if cars == 0:
                        expected.append(SortedBag.of({Card.LOCOMOTIVE: locomotives}))
                    else:
                        expected.append(SortedBag.of({
                            card: cars,
                            Card.LOCOMOTIVE: locomotives
                        }))
                assert route.possible_claim_cards() == expected

    def test_route_possible_claim_cards_works_on_underground_neutral_route(self):
        """Test possible_claim_cards for underground neutral routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            route = Route("id", s1, s2, length, Level.UNDERGROUND, None)
            expected = []
            for locomotives in range(length + 1):
                cars = length - locomotives
                if cars == 0:
                    expected.append(SortedBag.of({Card.LOCOMOTIVE: locomotives}))
                else:
                    for card in CAR_CARDS:
                        expected.append(SortedBag.of({
                            card: cars,
                            Card.LOCOMOTIVE: locomotives
                        }))
            assert route.possible_claim_cards() == expected

    def test_route_additional_claim_cards_count_works_with_colored_cards_only(self):
        """Test additional_claim_cards_count with colored car cards."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            for color in COLORS:
                matching_card = Card.of(color)
                non_matching_card = Card.WHITE if color == Color.BLACK else Card.BLACK
                claim_cards = SortedBag.of({matching_card: length})
                route = Route("id", s1, s2, length, Level.UNDERGROUND, color)

                for m in range(4):
                    for locomotives in range(m + 1):
                        drawn = SortedBag.of({
                            Card.LOCOMOTIVE: locomotives,
                            matching_card: m - locomotives,
                            non_matching_card: 3 - m
                        })
                        assert route.additional_claim_cards_count(claim_cards, drawn) == m

    def test_route_additional_claim_cards_count_works_with_locomotives_only(self):
        """Test additional_claim_cards_count with locomotives only."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            for color in COLORS:
                matching_card = Card.of(color)
                non_matching_card = Card.WHITE if color == Color.BLACK else Card.BLACK
                claim_cards = SortedBag.of({Card.LOCOMOTIVE: length})
                route = Route("id", s1, s2, length, Level.UNDERGROUND, color)

                for m in range(4):
                    for locomotives in range(m + 1):
                        drawn = SortedBag.of({
                            Card.LOCOMOTIVE: locomotives,
                            matching_card: m - locomotives,
                            non_matching_card: 3 - m
                        })
                        assert route.additional_claim_cards_count(claim_cards, drawn) == locomotives

    def test_route_additional_claim_cards_count_works_with_mixed_cards(self):
        """Test additional_claim_cards_count with mixed cards."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(2, 7):
            for color in COLORS:
                matching_card = Card.of(color)
                non_matching_card = Card.WHITE if color == Color.BLACK else Card.BLACK
                route = Route("id", s1, s2, length, Level.UNDERGROUND, color)

                for claim_loc in range(1, length):
                    claim_cards = SortedBag.of({
                        matching_card: length - claim_loc,
                        Card.LOCOMOTIVE: claim_loc
                    })

                    for m in range(4):
                        for locomotives in range(m + 1):
                            drawn = SortedBag.of({
                                Card.LOCOMOTIVE: locomotives,
                                matching_card: m - locomotives,
                                non_matching_card: 3 - m
                            })
                            assert route.additional_claim_cards_count(claim_cards, drawn) == m

    def test_route_claim_points_returns_claim_points(self):
        """Test that claim_points returns the correct points for route lengths."""
        expected_claim_points = [None, 1, 2, 4, 7, 10, 15]
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        for length in range(1, 7):
            route = Route("id", s1, s2, length, Level.OVERGROUND, Color.BLACK)
            assert route.claim_points() == expected_claim_points[length]
