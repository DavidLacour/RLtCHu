"""Route class representing a railway connection between two stations."""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, unique
from typing import List, Optional, TYPE_CHECKING
from functools import total_ordering

from .color import Color
from .card import Card, CARS
from .station import Station
from .sorted_bag import SortedBag
from . import constants

if TYPE_CHECKING:
    pass


@unique
class Level(Enum):
    """Route level - surface or underground (tunnel)."""

    OVERGROUND = "OVERGROUND"  # Regular surface route
    UNDERGROUND = "UNDERGROUND"  # Tunnel - requires additional cards


@total_ordering
@dataclass(frozen=True, slots=True)
class Route:
    """
    An immutable route connecting two stations.

    Routes can be claimed by players using cards. The requirements
    depend on the route's length, color, and level (surface/tunnel).
    """

    id: str
    station1: Station
    station2: Station
    length: int
    level: Level
    color: Optional[Color]  # None for neutral routes

    def __post_init__(self):
        """Validate route data after initialization."""
        if self.id is None:
            raise TypeError("Route id cannot be None")
        if self.station1 is None or self.station2 is None:
            raise TypeError("Route stations cannot be None")
        if self.level is None:
            raise TypeError("Route level cannot be None")
        if self.station1 == self.station2:
            raise ValueError("Route must connect two different stations")
        if not (constants.MIN_ROUTE_LENGTH <= self.length <= constants.MAX_ROUTE_LENGTH):
            raise ValueError(
                f"Route length must be between {constants.MIN_ROUTE_LENGTH} and "
                f"{constants.MAX_ROUTE_LENGTH}, got {self.length}"
            )

    def stations(self) -> List[Station]:
        """Return both stations as a list."""
        return [self.station1, self.station2]

    def station_opposite(self, station: Station) -> Station:
        """
        Return the station at the other end of this route.

        Args:
            station: One of the route's stations

        Raises:
            ValueError: If the given station is not part of this route
        """
        if station == self.station1:
            return self.station2
        elif station == self.station2:
            return self.station1
        else:
            raise ValueError(f"Station {station} is not part of route {self.id}")

    def possible_claim_cards(self) -> List[SortedBag[Card]]:
        """
        Return all possible card combinations that can be used to claim this route.

        For surface routes:
        - N cards of the route's color (if colored)
        - N cards of any single color (if neutral)

        For tunnels:
        - Same as surface, plus combinations with locomotives
        - Sorted by number of locomotives (ascending)

        Returns:
            List of SortedBags, each representing a valid claim option
        """
        result: List[SortedBag[Card]] = []

        if self.level == Level.OVERGROUND:
            # Surface route: simple color matching
            if self.color is not None:
                # Colored route: only matching wagon cards
                card = Card.of(self.color)
                result.append(SortedBag.of_count(self.length, card))
            else:
                # Neutral route: any single color works
                for car_card in CARS:
                    result.append(SortedBag.of_count(self.length, car_card))
        else:
            # Tunnel: combinations with locomotives
            # Generate options with increasing number of locomotives
            for num_locomotives in range(self.length + 1):
                num_wagons = self.length - num_locomotives

                if self.color is not None:
                    # Colored tunnel: matching wagons + locomotives
                    card = Card.of(self.color)
                    if num_wagons > 0:
                        bag = SortedBag.of_count(num_wagons, card).union(
                            SortedBag.of_count(num_locomotives, Card.LOCOMOTIVE)
                        )
                    else:
                        bag = SortedBag.of_count(num_locomotives, Card.LOCOMOTIVE)
                    result.append(bag)
                else:
                    # Neutral tunnel: any single color + locomotives
                    if num_wagons > 0:
                        for car_card in CARS:
                            bag = SortedBag.of_count(num_wagons, car_card).union(
                                SortedBag.of_count(num_locomotives, Card.LOCOMOTIVE)
                            )
                            result.append(bag)
                    else:
                        # All locomotives
                        result.append(SortedBag.of_count(num_locomotives, Card.LOCOMOTIVE))

        return result

    def additional_claim_cards_count(
        self, claim_cards: SortedBag[Card], drawn_cards: SortedBag[Card]
    ) -> int:
        """
        Calculate the number of additional cards needed to claim a tunnel.

        When claiming a tunnel, 3 cards are drawn from the deck.
        For each drawn card that matches the claim cards (same color or locomotive),
        the player must play one additional card of the same type.

        Args:
            claim_cards: The cards the player initially played
            drawn_cards: The 3 cards drawn from the deck

        Returns:
            Number of additional cards required (0-3)

        Raises:
            ValueError: If this is not a tunnel route
        """
        if self.level != Level.UNDERGROUND:
            raise ValueError("additional_claim_cards_count only applies to tunnels")

        # Determine the color being used to claim (if any)
        claim_color: Optional[Color] = None
        for card in claim_cards:
            if card.color is not None:
                claim_color = card.color
                break

        # Count matching drawn cards
        count = 0
        for card in drawn_cards:
            if card == Card.LOCOMOTIVE:
                # Locomotives always match
                count += 1
            elif claim_color is not None and card.color == claim_color:
                # Wagon card matches the claim color
                count += 1

        return count

    def claim_points(self) -> int:
        """Return the number of points awarded for claiming this route."""
        return constants.ROUTE_CLAIM_POINTS[self.length]

    def __lt__(self, other: Route) -> bool:
        """Compare routes by id for sorting."""
        if not isinstance(other, Route):
            return NotImplemented
        return self.id < other.id

    def __str__(self) -> str:
        """Return a human-readable representation."""
        return f"{self.station1.name} - {self.station2.name}"

    def __repr__(self) -> str:
        """Return a detailed representation."""
        return f"Route({self.id!r}, {self.station1.name!r}, {self.station2.name!r}, {self.length}, {self.level.name}, {self.color})"
