"""Ticket class representing a player objective."""

from __future__ import annotations
from typing import List, Tuple, Union, TYPE_CHECKING
from functools import total_ordering

from .trip import Trip

if TYPE_CHECKING:
    from .connectivity import StationConnectivity
    from .station import Station


@total_ordering
class Ticket:
    """
    An immutable ticket containing one or more trips.

    A ticket represents a player objective. It can contain multiple
    trips (alternative destinations from the same origin). The player
    earns points for the best completed trip, or loses the minimum
    points if none are completed.

    Can be constructed either with:
    - Ticket(trips_tuple) - for multi-trip tickets
    - Ticket(from_station, to_station, points) - for single-trip tickets
    """

    __slots__ = ('trips', 'text')

    def __init__(self, arg1, arg2=None, arg3=None):
        """
        Create a Ticket.

        Args (option 1 - single trip):
            arg1: From station
            arg2: To station
            arg3: Points for the trip

        Args (option 2 - multiple trips):
            arg1: Tuple of Trip objects
        """
        if arg2 is not None and arg3 is not None:
            # Constructor with (from, to, points)
            trips = (Trip(arg1, arg2, arg3),)
        elif isinstance(arg1, (tuple, list)):
            # Constructor with tuple/list of trips
            trips = tuple(arg1)
        else:
            raise TypeError(
                "Ticket() requires either (from_station, to_station, points) "
                "or (trips_tuple,)"
            )

        if not trips:
            raise ValueError("Ticket must have at least one trip")

        object.__setattr__(self, 'trips', trips)
        object.__setattr__(self, 'text', self._compute_text())

    @classmethod
    def create(cls, trips: List[Trip]) -> Ticket:
        """
        Create a ticket from a list of trips.

        Args:
            trips: Non-empty list of trips with the same origin

        Returns:
            A new Ticket
        """
        return cls(tuple(trips))

    @classmethod
    def single(cls, from_station, to_station, points: int) -> Ticket:
        """
        Create a ticket with a single trip.

        Args:
            from_station: Departure station
            to_station: Arrival station
            points: Points for completing the trip

        Returns:
            A new Ticket with one trip
        """
        return cls.create([Trip(from_station, to_station, points)])

    def _compute_text(self) -> str:
        """Compute the text representation of this ticket."""
        if len(self.trips) == 1:
            trip = self.trips[0]
            return f"{trip.from_station.name} - {trip.to_station.name} ({trip.points})"

        # Check if all origins have the same name (e.g., all "France" stations)
        origin_names = {trip.from_station.name for trip in self.trips}

        if len(origin_names) == 1:
            # Single origin name, multiple destinations
            origin = self.trips[0].from_station.name

            # Group destinations by name and keep the points for each unique name
            dest_points = {}
            for trip in self.trips:
                dest_name = trip.to_station.name
                # Keep the same points (they should be same for same destination name)
                if dest_name not in dest_points:
                    dest_points[dest_name] = trip.points

            destinations = ", ".join(
                f"{name} ({pts})"
                for name, pts in sorted(dest_points.items())
            )
            return f"{origin} - {{{destinations}}}"
        else:
            # Multiple origin names (country-to-country ticket)
            # Group by destination name
            dest_points = {}
            for trip in self.trips:
                dest_name = trip.to_station.name
                if dest_name not in dest_points:
                    dest_points[dest_name] = trip.points

            # Use first origin name as representative
            origin_str = sorted(origin_names)[0]

            destinations = ", ".join(
                f"{name} ({pts})"
                for name, pts in sorted(dest_points.items())
            )
            return f"{origin_str} - {{{destinations}}}"

    def points(self, connectivity: StationConnectivity) -> int:
        """
        Calculate the points for this ticket based on connectivity.

        Returns the maximum points if any trip is completed,
        or the minimum (most negative) points if none are completed.

        Args:
            connectivity: Object to check if stations are connected

        Returns:
            Points earned (positive) or lost (negative)
        """
        trip_points = [trip.trip_points(connectivity) for trip in self.trips]

        # If any trip is connected, return the best (maximum) score
        # If none are connected, all scores are negative - return the best (least negative)
        return max(trip_points)

    def __lt__(self, other: Ticket) -> bool:
        """Compare tickets alphabetically by text."""
        if not isinstance(other, Ticket):
            return NotImplemented
        return self.text < other.text

    def __eq__(self, other) -> bool:
        """Compare tickets by their trips."""
        if not isinstance(other, Ticket):
            return NotImplemented
        return self.trips == other.trips

    def __str__(self) -> str:
        """Return the text representation."""
        return self.text

    def __repr__(self) -> str:
        """Return a detailed representation."""
        return f"Ticket({self.text!r})"

    def __hash__(self) -> int:
        """Return hash based on trips."""
        return hash(self.trips)

    def __setattr__(self, name, value):
        """Prevent modification of attributes."""
        raise AttributeError(f"Cannot modify immutable Ticket object")

    def __delattr__(self, name):
        """Prevent deletion of attributes."""
        raise AttributeError(f"Cannot modify immutable Ticket object")
