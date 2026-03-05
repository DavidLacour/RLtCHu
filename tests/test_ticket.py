"""Tests for the Ticket class - ported from Java TicketTest.java"""

import pytest
from tchu.game.station import Station
from tchu.game.trip import Trip
from tchu.game.ticket import Ticket
from tchu.game.connectivity import StationConnectivity


class FullConnectivity(StationConnectivity):
    """A connectivity that connects all stations."""
    def connected(self, s1: Station, s2: Station) -> bool:
        return True


class TestConnectivity(StationConnectivity):
    """A configurable connectivity for testing."""
    def __init__(self, stations1: list, stations2: list):
        assert len(stations1) == len(stations2)
        self._stations1 = list(stations1)
        self._stations2 = list(stations2)

    def connected(self, s1: Station, s2: Station) -> bool:
        for t1, t2 in zip(self._stations1, self._stations2):
            if (t1 == s1 and t2 == s2) or (t1 == s2 and t2 == s1):
                return True
        return False


class TestMap:
    """Test map with stations and tickets for testing."""
    def __init__(self):
        # Stations - cities
        self.BER = Station(0, "Berne")
        self.LAU = Station(1, "Lausanne")
        self.STG = Station(2, "Saint-Gall")

        # Stations - countries
        self.DE1 = Station(3, "Allemagne")
        self.DE2 = Station(4, "Allemagne")
        self.DE3 = Station(5, "Allemagne")
        self.AT1 = Station(6, "Autriche")
        self.AT2 = Station(7, "Autriche")
        self.IT1 = Station(8, "Italie")
        self.IT2 = Station(9, "Italie")
        self.IT3 = Station(10, "Italie")
        self.FR1 = Station(11, "France")
        self.FR2 = Station(12, "France")

        # Countries
        self.DE = [self.DE1, self.DE2, self.DE3]
        self.AT = [self.AT1, self.AT2]
        self.IT = [self.IT1, self.IT2, self.IT3]
        self.FR = [self.FR1, self.FR2]

        # Tickets
        self.LAU_STG = Ticket.single(self.LAU, self.STG, 13)
        self.LAU_BER = Ticket.single(self.LAU, self.BER, 2)
        self.BER_NEIGHBORS = self._ticket_to_neighbors([self.BER], 6, 11, 8, 5)
        self.FR_NEIGHBORS = self._ticket_to_neighbors(self.FR, 5, 14, 11, 0)

    def _ticket_to_neighbors(self, from_stations, de, at, it, fr):
        trips = []
        if de != 0:
            trips.extend(Trip.all(from_stations, self.DE, de))
        if at != 0:
            trips.extend(Trip.all(from_stations, self.AT, at))
        if it != 0:
            trips.extend(Trip.all(from_stations, self.IT, it))
        if fr != 0:
            trips.extend(Trip.all(from_stations, self.FR, fr))
        return Ticket.create(trips)


class TestTicket:
    """Tests for the Ticket class."""

    def test_constructor_fails_with_no_trips(self):
        """Test that creating a ticket with no trips raises ValueError."""
        with pytest.raises(ValueError):
            Ticket.create([])

    def test_text_is_correct_for_simple_ticket(self):
        """Test text format for simple point-to-point ticket."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        t = Ticket.single(s1, s2, 1)
        assert t.text == "From - To (1)"

    def test_text_is_correct_for_single_trip_ticket(self):
        """Test text format for single trip ticket."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        t = Ticket.create([Trip(s1, s2, 15)])
        assert t.text == "From - To (15)"

    def test_text_is_correct_for_multiple_trip_ticket(self):
        """Test text format for multiple trip ticket."""
        test_map = TestMap()
        assert test_map.BER_NEIGHBORS.text == \
            "Berne - {Allemagne (6), Autriche (11), France (5), Italie (8)}"
        assert test_map.FR_NEIGHBORS.text == \
            "France - {Allemagne (5), Autriche (14), Italie (11)}"

    def test_points_are_correct_with_no_connectivity(self):
        """Test points calculation with no connectivity."""
        test_map = TestMap()
        connectivity = TestConnectivity([], [])
        assert test_map.LAU_STG.points(connectivity) == -13
        assert test_map.BER_NEIGHBORS.points(connectivity) == -5
        assert test_map.FR_NEIGHBORS.points(connectivity) == -5

    def test_points_are_correct_with_full_connectivity(self):
        """Test points calculation with full connectivity."""
        test_map = TestMap()
        connectivity = FullConnectivity()
        assert test_map.LAU_STG.points(connectivity) == +13
        assert test_map.BER_NEIGHBORS.points(connectivity) == +11
        assert test_map.FR_NEIGHBORS.points(connectivity) == +14

    def test_points_are_correct_with_partial_connectivity(self):
        """Test points calculation with partial connectivity."""
        test_map = TestMap()
        connectivity = TestConnectivity(
            [test_map.LAU, test_map.BER, test_map.BER, test_map.FR1, test_map.FR2, test_map.FR2],
            [test_map.BER, test_map.FR2, test_map.DE3, test_map.IT1, test_map.IT2, test_map.DE1]
        )
        assert test_map.LAU_STG.points(connectivity) == -13
        assert test_map.BER_NEIGHBORS.points(connectivity) == +6
        assert test_map.FR_NEIGHBORS.points(connectivity) == +11

    def test_compare_to_works_on_known_tickets(self):
        """Test compareTo works correctly."""
        test_map = TestMap()
        assert test_map.LAU_BER < test_map.LAU_STG
        assert test_map.LAU_BER > test_map.FR_NEIGHBORS
        assert not (test_map.LAU_BER < test_map.LAU_BER)
        assert not (test_map.LAU_BER > test_map.LAU_BER)
