"""Tests for the Trip class - ported from Java TripTest.java"""

import pytest
from tchu.game.station import Station
from tchu.game.trip import Trip


class TestTrip:
    """Tests for the Trip class."""

    def test_trip_constructor_fails_with_negative_points(self):
        """Test that creating a trip with negative points raises ValueError."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        with pytest.raises(ValueError):
            Trip(s1, s2, -1)

    def test_trip_constructor_fails_with_zero_points(self):
        """Test that creating a trip with zero points raises ValueError."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        with pytest.raises(ValueError):
            Trip(s1, s2, 0)

    def test_trip_constructor_fails_with_null_station(self):
        """Test that creating a trip with None station raises TypeError."""
        s1 = Station(0, "From")
        with pytest.raises(TypeError):
            Trip(None, s1, 1)
        with pytest.raises(TypeError):
            Trip(s1, None, 1)

    def test_trip_from_returns_from_station(self):
        """Test that from_station returns the departure station."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        trip = Trip(s1, s2, 10)
        assert trip.from_station == s1

    def test_trip_to_returns_to_station(self):
        """Test that to_station returns the destination station."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        trip = Trip(s1, s2, 10)
        assert trip.to_station == s2

    def test_trip_points_returns_points(self):
        """Test that points returns the point value."""
        s1 = Station(0, "From")
        s2 = Station(1, "To")
        for points in range(1, 20):
            trip = Trip(s1, s2, points)
            assert trip.points == points

    def test_trip_all_creates_all_combinations(self):
        """Test that Trip.all() creates all combinations of trips."""
        from_stations = [Station(i, f"From{i}") for i in range(3)]
        to_stations = [Station(i + 10, f"To{i}") for i in range(4)]
        points = 5

        trips = Trip.all(from_stations, to_stations, points)

        assert len(trips) == 12  # 3 * 4 = 12

        # Check all combinations are present
        for f in from_stations:
            for t in to_stations:
                found = any(
                    trip.from_station == f and trip.to_station == t and trip.points == points
                    for trip in trips
                )
                assert found

    def test_trip_all_fails_with_empty_from(self):
        """Test that Trip.all() fails with empty from list."""
        to_stations = [Station(0, "To")]
        with pytest.raises(ValueError):
            Trip.all([], to_stations, 5)

    def test_trip_all_fails_with_empty_to(self):
        """Test that Trip.all() fails with empty to list."""
        from_stations = [Station(0, "From")]
        with pytest.raises(ValueError):
            Trip.all(from_stations, [], 5)
