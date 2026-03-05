"""PublicPlayerState - Public information about a player's state."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List

from .route import Route
from . import constants


@dataclass(frozen=True, slots=True)
class PublicPlayerState:
    """
    Public information about a player's state.

    This includes:
    - Number of tickets (not their contents)
    - Number of cards in hand (not their contents)
    - Routes claimed by the player
    - Derived: remaining cars, claim points
    """

    ticket_count: int
    card_count: int
    routes: tuple  # tuple[Route, ...]

    def __post_init__(self):
        """Validate state after initialization."""
        if self.ticket_count < 0:
            raise ValueError(f"Ticket count must be non-negative, got {self.ticket_count}")
        if self.card_count < 0:
            raise ValueError(f"Card count must be non-negative, got {self.card_count}")

    @classmethod
    def create(cls, ticket_count: int, card_count: int, routes: List[Route]) -> PublicPlayerState:
        """Create a PublicPlayerState from components."""
        return cls(ticket_count, card_count, tuple(routes))

    def car_count(self) -> int:
        """Return the number of remaining train cars."""
        used = sum(route.length for route in self.routes)
        return constants.INITIAL_CAR_COUNT - used

    def claim_points(self) -> int:
        """Return the points from claimed routes."""
        return sum(route.claim_points() for route in self.routes)

    def routes_list(self) -> List[Route]:
        """Return the routes as a list."""
        return list(self.routes)

    def __repr__(self) -> str:
        """Return a string representation."""
        return (
            f"PublicPlayerState(tickets={self.ticket_count}, cards={self.card_count}, "
            f"routes={len(self.routes)}, cars={self.car_count()}, points={self.claim_points()})"
        )
