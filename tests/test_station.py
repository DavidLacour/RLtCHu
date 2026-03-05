"""Tests for the Station class - ported from Java StationTest.java"""

import pytest
import random
import string
from tchu.game.station import Station


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021


def random_name(rng: random.Random, length: int) -> str:
    """Generate a random lowercase name of the specified length."""
    return ''.join(rng.choices(string.ascii_lowercase, k=length))


class TestStation:
    """Tests for the Station class."""

    def test_station_constructor_fails_for_negative_id(self):
        """Test that creating a station with a negative ID raises ValueError."""
        with pytest.raises(ValueError):
            Station(-1, "Lausanne")

    def test_id_accessor_works(self):
        """Test that the id property returns the correct station ID."""
        rng = random.Random(RANDOM_SEED)
        for _ in range(RANDOM_ITERATIONS):
            station_id = rng.randint(0, 2**31 - 1)
            station = Station(station_id, "Lausanne")
            assert station.id == station_id

    def test_name_accessor_works(self):
        """Test that the name property returns the correct station name."""
        rng = random.Random(RANDOM_SEED)
        for _ in range(RANDOM_ITERATIONS):
            name = random_name(rng, 1 + rng.randint(0, 9))
            station = Station(1, name)
            assert station.name == name

    def test_station_to_string_returns_name(self):
        """Test that str(station) returns the station name."""
        rng = random.Random(RANDOM_SEED)
        for _ in range(RANDOM_ITERATIONS):
            name = random_name(rng, 1 + rng.randint(0, 9))
            station = Station(1, name)
            assert str(station) == name
