"""StationPartition - Union-Find for station connectivity."""

from __future__ import annotations
from typing import Dict, List

from .station import Station
from .connectivity import StationConnectivity


class StationPartition(StationConnectivity):
    """
    An immutable partition of stations into connected groups.

    Uses a flattened Union-Find structure where each station directly
    points to its representative, allowing O(1) connectivity checks.
    """

    __slots__ = ('_representatives',)

    def __init__(self, representatives: Dict[int, int]):
        """
        Private constructor. Use Builder to create partitions.

        Args:
            representatives: Mapping from station id to representative id
        """
        self._representatives = representatives

    def connected(self, s1: Station, s2: Station) -> bool:
        """
        Check if two stations are connected.

        Args:
            s1: First station
            s2: Second station

        Returns:
            True if the stations are in the same partition
        """
        # Get representatives (default to self if not in map)
        rep1 = self._representatives.get(s1.id, s1.id)
        rep2 = self._representatives.get(s2.id, s2.id)
        return rep1 == rep2

    def __repr__(self) -> str:
        """Return a string representation."""
        return f"StationPartition({len(set(self._representatives.values()))} groups)"


class StationPartitionBuilder:
    """
    Builder for creating StationPartition instances.

    Uses Union-Find with path compression for efficient construction.
    """

    __slots__ = ('_station_count', '_parent', '_rank')

    def __init__(self, station_count: int):
        """
        Create a builder for the given number of stations.

        Args:
            station_count: Total number of stations (determines valid id range)
        """
        if station_count < 0:
            raise ValueError("station_count must be non-negative")

        self._station_count = station_count
        # Initially each station is its own parent
        self._parent: Dict[int, int] = {}
        # Rank for union by rank optimization
        self._rank: Dict[int, int] = {}

    def _find(self, station_id: int) -> int:
        """
        Find the representative of a station's set (with path compression).

        Args:
            station_id: The station's id

        Returns:
            The representative id of the station's set
        """
        if station_id not in self._parent:
            # Station not yet connected to anything - it's its own representative
            return station_id

        # Path compression: make all nodes point directly to root
        if self._parent[station_id] != station_id:
            self._parent[station_id] = self._find(self._parent[station_id])
        return self._parent[station_id]

    def connect(self, s1: Station, s2: Station) -> StationPartitionBuilder:
        """
        Connect two stations (union their sets).

        Args:
            s1: First station
            s2: Second station

        Returns:
            self for chaining
        """
        root1 = self._find(s1.id)
        root2 = self._find(s2.id)

        if root1 == root2:
            return self  # Already connected

        # Initialize parents if needed
        if root1 not in self._parent:
            self._parent[root1] = root1
            self._rank[root1] = 0
        if root2 not in self._parent:
            self._parent[root2] = root2
            self._rank[root2] = 0

        # Union by rank
        rank1 = self._rank.get(root1, 0)
        rank2 = self._rank.get(root2, 0)

        if rank1 < rank2:
            self._parent[root1] = root2
        elif rank1 > rank2:
            self._parent[root2] = root1
        else:
            self._parent[root2] = root1
            self._rank[root1] = rank1 + 1

        return self

    def build(self) -> StationPartition:
        """
        Build the partition with flattened structure.

        Returns:
            An immutable StationPartition
        """
        # Flatten: ensure all nodes point directly to their final representative
        representatives: Dict[int, int] = {}

        for station_id in range(self._station_count):
            rep = self._find(station_id)
            representatives[station_id] = rep

        return StationPartition(representatives)


# Add Builder as a nested class alias for API compatibility
StationPartition.Builder = StationPartitionBuilder
