"""Trip class representing a single trip between two stations."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, TYPE_CHECKING

from .station import Station

if TYPE_CHECKING:
    from .connectivity import StationConnectivity


@dataclass(frozen=True, slots=True)
class Trip:
    """
    An immutable trip between two stations with associated points.

    A Trip is a component of a Ticket. Players earn points if
    they connect the trip's stations, or lose points if they don't.
    """

    from_station: Station
    to_station: Station
    points: int

    def __post_init__(self):
        """Validate trip data after initialization."""
        if self.from_station is None or self.to_station is None:
            raise TypeError("Stations cannot be None")
        if self.points <= 0:
            raise ValueError(f"Trip points must be positive, got {self.points}")

    @classmethod
    def all(
        cls, from_stations: List[Station], to_stations: List[Station], points: int
    ) -> List[Trip]:
        """
        Create all possible trips between two lists of stations.

        Args:
            from_stations: List of departure stations (non-empty)
            to_stations: List of arrival stations (non-empty)
            points: Points value for each trip

        Returns:
            List of all from × to trips

        Raises:
            ValueError: If either station list is empty
        """
        if not from_stations:
            raise ValueError("from_stations cannot be empty")
        if not to_stations:
            raise ValueError("to_stations cannot be empty")
        result: List[Trip] = []
        for from_s in from_stations:
            for to_s in to_stations:
                result.append(cls(from_s, to_s, points))
        return result

    def trip_points(self, connectivity: StationConnectivity) -> int:
        """
        Calculate points for this trip based on connectivity.

        Args:
            connectivity: Object to check if stations are connected

        Returns:
            Positive points if connected, negative points if not
        """
        if connectivity.connected(self.from_station, self.to_station):
            return self.points
        else:
            return -self.points

    def __str__(self) -> str:
        """Return a human-readable representation."""
        return f"{self.from_station.name} - {self.to_station.name} ({self.points})"

    def __repr__(self) -> str:
        """Return a detailed representation."""
        return f"Trip({self.from_station.name!r}, {self.to_station.name!r}, {self.points})"
