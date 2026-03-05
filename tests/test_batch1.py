"""Tests for Batch 1: Color, Card, Station, Constants."""

import pytest
from tchu.game.color import Color, ALL as ALL_COLORS, COUNT as COLOR_COUNT
from tchu.game.card import Card, ALL as ALL_CARDS, CARS, COUNT as CARD_COUNT
from tchu.game.station import Station
from tchu.game import constants


class TestColor:
    """Test Color enum."""

    def test_all_colors_count(self):
        assert COLOR_COUNT == 8

    def test_all_colors_list(self):
        assert len(ALL_COLORS) == 8
        assert Color.BLACK in ALL_COLORS
        assert Color.WHITE in ALL_COLORS

    def test_color_ordering(self):
        assert Color.BLACK < Color.VIOLET
        assert Color.VIOLET < Color.BLUE

    def test_colors_sortable(self):
        colors = [Color.WHITE, Color.BLACK, Color.BLUE]
        sorted_colors = sorted(colors)
        assert sorted_colors[0] == Color.BLACK
        assert sorted_colors[-1] == Color.WHITE


class TestCard:
    """Test Card enum."""

    def test_all_cards_count(self):
        assert CARD_COUNT == 9

    def test_cars_count(self):
        assert len(CARS) == 8
        assert Card.LOCOMOTIVE not in CARS

    def test_of_color(self):
        assert Card.of(Color.BLACK) == Card.BLACK
        assert Card.of(Color.BLUE) == Card.BLUE
        assert Card.of(Color.WHITE) == Card.WHITE

    def test_wagon_card_color(self):
        assert Card.BLACK.color == Color.BLACK
        assert Card.BLUE.color == Color.BLUE

    def test_locomotive_color_is_none(self):
        assert Card.LOCOMOTIVE.color is None

    def test_card_ordering(self):
        assert Card.BLACK < Card.VIOLET
        assert Card.WHITE < Card.LOCOMOTIVE

    def test_cards_sortable(self):
        cards = [Card.LOCOMOTIVE, Card.BLACK, Card.BLUE]
        sorted_cards = sorted(cards)
        assert sorted_cards[0] == Card.BLACK
        assert sorted_cards[-1] == Card.LOCOMOTIVE


class TestStation:
    """Test Station class."""

    def test_station_creation(self):
        station = Station(0, "Test City")
        assert station.id == 0
        assert station.name == "Test City"

    def test_station_immutable(self):
        station = Station(0, "Test")
        with pytest.raises(Exception):  # FrozenInstanceError
            station.id = 1

    def test_station_negative_id_raises(self):
        with pytest.raises(ValueError):
            Station(-1, "Invalid")

    def test_station_equality(self):
        s1 = Station(0, "City")
        s2 = Station(0, "City")
        s3 = Station(1, "City")
        assert s1 == s2
        assert s1 != s3

    def test_station_hashable(self):
        s1 = Station(0, "City")
        s2 = Station(0, "City")
        assert hash(s1) == hash(s2)

    def test_station_ordering(self):
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        assert s1 < s2 < s3

    def test_station_sortable(self):
        stations = [Station(2, "C"), Station(0, "A"), Station(1, "B")]
        sorted_stations = sorted(stations)
        assert sorted_stations[0].id == 0
        assert sorted_stations[-1].id == 2

    def test_station_str(self):
        station = Station(0, "Zurich")
        assert str(station) == "Zurich"


class TestConstants:
    """Test game constants."""

    def test_card_counts(self):
        assert constants.CAR_CARDS_COUNT == 12
        assert constants.LOCOMOTIVE_CARDS_COUNT == 14
        assert constants.TOTAL_CARDS_COUNT == 110

    def test_face_up_slots(self):
        assert constants.DECK_SLOT == -1
        assert constants.FACE_UP_CARDS_COUNT == 5
        assert len(constants.FACE_UP_CARD_SLOTS) == 5

    def test_initial_distribution(self):
        assert constants.INITIAL_TICKETS_COUNT == 5
        assert constants.INITIAL_CARDS_COUNT == 4
        assert constants.INITIAL_CAR_COUNT == 40

    def test_in_game_drawing(self):
        assert constants.IN_GAME_TICKETS_COUNT == 3
        assert constants.DISCARDABLE_TICKETS_COUNT == 2
        assert constants.ADDITIONAL_TUNNEL_CARDS == 3

    def test_route_points(self):
        assert constants.ROUTE_CLAIM_POINTS[1] == 1
        assert constants.ROUTE_CLAIM_POINTS[2] == 2
        assert constants.ROUTE_CLAIM_POINTS[3] == 4
        assert constants.ROUTE_CLAIM_POINTS[4] == 7
        assert constants.ROUTE_CLAIM_POINTS[5] == 10
        assert constants.ROUTE_CLAIM_POINTS[6] == 15

    def test_route_length_bounds(self):
        assert constants.MIN_ROUTE_LENGTH == 1
        assert constants.MAX_ROUTE_LENGTH == 6

    def test_longest_trail_bonus(self):
        assert constants.LONGEST_TRAIL_BONUS_POINTS == 10
