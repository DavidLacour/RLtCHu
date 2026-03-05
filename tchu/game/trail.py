"""Trail class for finding the longest path through routes."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .station import Station
from .route import Route


@dataclass(frozen=True, slots=True)
class Trail:
    """
    An immutable trail (path) through a network of routes.

    A trail is a sequence of connected routes that doesn't reuse any route.
    It has a starting station, an ending station, and a length equal to
    the sum of the lengths of its routes.

    Note: A trail can pass through the same station multiple times,
    but cannot use the same route twice.
    """

    _station1: Optional[Station]  # Start station (None for empty trail)
    _station2: Optional[Station]  # End station (None for empty trail)
    _routes: tuple  # tuple[Route, ...] - the routes in order
    _length: int  # Total length (sum of route lengths)

    @classmethod
    def empty(cls) -> Trail:
        """Create an empty trail."""
        return cls(None, None, (), 0)

    @classmethod
    def _from_routes(
        cls, station1: Station, station2: Station, routes: List[Route]
    ) -> Trail:
        """Create a trail from a list of routes."""
        length = sum(r.length for r in routes)
        return cls(station1, station2, tuple(routes), length)

    @classmethod
    def longest(cls, routes: List[Route]) -> Trail:
        """
        Find the longest possible trail using the given routes.

        Uses the exhaustive search algorithm from the course:
        - Start with single-route trails (in both directions)
        - Repeatedly extend trails with unused adjacent routes
        - Track the longest trail found

        A trail can revisit stations but not routes.

        Args:
            routes: List of available routes

        Returns:
            The longest trail possible, or empty trail if no routes
        """
        if not routes:
            return cls.empty()

        # cs = list of trails: (start_station, end_station, ordered_routes_tuple)
        # Each route creates two trails (one in each direction)
        # We keep routes in order to avoid reconstruction issues
        cs: List[Tuple[Station, Station, Tuple[Route, ...]]] = []
        for route in routes:
            cs.append((route.station1, route.station2, (route,)))
            cs.append((route.station2, route.station1, (route,)))

        longest_trail = cls.empty()
        all_routes = set(routes)

        # Process all trails of increasing route count
        while cs:
            # Check if any current trail is the longest
            for start, end, route_tuple in cs:
                trail_length = sum(r.length for r in route_tuple)
                if trail_length > longest_trail.length:
                    longest_trail = cls._from_routes(start, end, list(route_tuple))

            # cs' = empty list
            cs_prime: List[Tuple[Station, Station, Tuple[Route, ...]]] = []

            # For each trail c in cs
            for start, end, route_tuple in cs:
                used_routes = set(route_tuple)
                # rs = routes not in c that can extend c
                for route in all_routes:
                    if route in used_routes:
                        continue  # Already used in this trail

                    # Check if route connects to the end station
                    if route.station1 == end:
                        # Extends to station2
                        cs_prime.append((start, route.station2, route_tuple + (route,)))
                    elif route.station2 == end:
                        # Extends to station1
                        cs_prime.append((start, route.station1, route_tuple + (route,)))

            cs = cs_prime

        return longest_trail

    @property
    def station1(self) -> Optional[Station]:
        """Return the starting station, or None for empty trail."""
        return self._station1

    @property
    def station2(self) -> Optional[Station]:
        """Return the ending station, or None for empty trail."""
        return self._station2

    @property
    def length(self) -> int:
        """Return the total length of the trail."""
        return self._length

    def is_empty(self) -> bool:
        """Return True if this is an empty trail."""
        return self._length == 0

    def routes(self) -> List[Route]:
        """Return the routes in this trail."""
        return list(self._routes)

    def __str__(self) -> str:
        """Return a human-readable representation."""
        if self.is_empty():
            return "Empty trail"

        # Build station sequence
        stations: List[str] = []
        if self._routes:
            # Start with first station
            current = self._station1
            stations.append(current.name)

            # Follow routes to build path
            for route in self._routes:
                current = route.station_opposite(current)
                stations.append(current.name)

        return f"{' - '.join(stations)} ({self._length})"

    def __repr__(self) -> str:
        """Return a detailed representation."""
        if self.is_empty():
            return "Trail.empty()"
        return f"Trail({self._station1.name!r} -> {self._station2.name!r}, length={self._length})"


