"""Tests for the StationPartition class - ported from Java StationPartitionTest.java"""

import pytest
from tchu.game.station import Station
from tchu.game.station_partition import StationPartition


class TestStationPartition:
    """Tests for the StationPartition class."""

    def test_partition_builder_creates_singletons(self):
        """Test that builder creates singletons for unconnected stations."""
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")

        builder = StationPartition.Builder(3)
        partition = builder.build()

        # Each station should be connected only to itself
        assert partition.connected(s1, s1)
        assert partition.connected(s2, s2)
        assert partition.connected(s3, s3)
        assert not partition.connected(s1, s2)
        assert not partition.connected(s1, s3)
        assert not partition.connected(s2, s3)

    def test_partition_builder_connect_creates_equivalence(self):
        """Test that connect creates equivalence classes."""
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")

        builder = StationPartition.Builder(3)
        builder.connect(s1, s2)
        partition = builder.build()

        assert partition.connected(s1, s2)
        assert partition.connected(s2, s1)  # Symmetric
        assert not partition.connected(s1, s3)
        assert not partition.connected(s2, s3)

    def test_partition_builder_connect_is_transitive(self):
        """Test that connect creates transitive equivalence."""
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        s4 = Station(3, "D")

        builder = StationPartition.Builder(4)
        builder.connect(s1, s2)
        builder.connect(s2, s3)
        partition = builder.build()

        # s1, s2, s3 should all be connected
        assert partition.connected(s1, s2)
        assert partition.connected(s2, s3)
        assert partition.connected(s1, s3)  # Transitive

        # s4 should be isolated
        assert not partition.connected(s1, s4)
        assert not partition.connected(s2, s4)
        assert not partition.connected(s3, s4)

    def test_partition_builder_merges_groups(self):
        """Test that connecting stations in different groups merges them."""
        s1 = Station(0, "A")
        s2 = Station(1, "B")
        s3 = Station(2, "C")
        s4 = Station(3, "D")

        builder = StationPartition.Builder(4)
        builder.connect(s1, s2)  # Group 1: {s1, s2}
        builder.connect(s3, s4)  # Group 2: {s3, s4}
        builder.connect(s2, s3)  # Merge: {s1, s2, s3, s4}
        partition = builder.build()

        # All should be connected
        assert partition.connected(s1, s2)
        assert partition.connected(s1, s3)
        assert partition.connected(s1, s4)
        assert partition.connected(s2, s3)
        assert partition.connected(s2, s4)
        assert partition.connected(s3, s4)

    def test_partition_connected_with_out_of_range_station(self):
        """Test connected with station ID >= station_count."""
        s1 = Station(0, "A")
        s5 = Station(5, "Outside")

        builder = StationPartition.Builder(3)
        partition = builder.build()

        # Stations outside range should not be connected to anything inside
        assert not partition.connected(s1, s5)
        # But should be connected to themselves
        assert partition.connected(s5, s5)

    def test_partition_with_large_network(self):
        """Test partition with a larger network."""
        num_stations = 50
        stations = [Station(i, f"S{i}") for i in range(num_stations)]

        builder = StationPartition.Builder(num_stations)

        # Create a chain: s0 - s1 - s2 - ... - s24
        for i in range(25):
            if i < 24:
                builder.connect(stations[i], stations[i + 1])

        # Create another chain: s25 - s26 - ... - s49
        for i in range(25, 50):
            if i < 49:
                builder.connect(stations[i], stations[i + 1])

        partition = builder.build()

        # First chain should all be connected
        assert partition.connected(stations[0], stations[24])
        assert partition.connected(stations[0], stations[12])

        # Second chain should all be connected
        assert partition.connected(stations[25], stations[49])
        assert partition.connected(stations[30], stations[40])

        # Two chains should not be connected
        assert not partition.connected(stations[0], stations[25])
        assert not partition.connected(stations[24], stations[25])

    def test_partition_connect_same_station(self):
        """Test that connecting a station to itself works."""
        s1 = Station(0, "A")
        s2 = Station(1, "B")

        builder = StationPartition.Builder(2)
        builder.connect(s1, s1)  # Should be no-op
        partition = builder.build()

        assert partition.connected(s1, s1)
        assert not partition.connected(s1, s2)
