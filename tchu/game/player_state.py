"""PlayerState - Complete player state including private cards and tickets."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

from .public_player_state import PublicPlayerState
from .card import Card, CARS
from .route import Route
from .ticket import Ticket
from .sorted_bag import SortedBag
from .station_partition import StationPartitionBuilder
from . import constants
from . import ch_map


@dataclass(frozen=True, slots=True)
class PlayerState(PublicPlayerState):
    """
    Complete player state including private information.

    Extends PublicPlayerState with:
    - The actual tickets held
    - The actual cards in hand
    """

    _tickets: SortedBag  # SortedBag[Ticket]
    _cards: SortedBag  # SortedBag[Card]

    def __post_init__(self):
        """Validate state after initialization."""
        # Validate counts (from parent)
        if self.ticket_count < 0:
            raise ValueError(f"Ticket count must be non-negative, got {self.ticket_count}")
        if self.card_count < 0:
            raise ValueError(f"Card count must be non-negative, got {self.card_count}")
        # Verify consistency
        if len(self._tickets) != self.ticket_count:
            raise ValueError(
                f"Ticket count mismatch: {self.ticket_count} vs {len(self._tickets)}"
            )
        if len(self._cards) != self.card_count:
            raise ValueError(
                f"Card count mismatch: {self.card_count} vs {len(self._cards)}"
            )

    @classmethod
    def initial(cls, initial_cards: SortedBag[Card]) -> PlayerState:
        """
        Create an initial player state with the given cards.

        Args:
            initial_cards: The initial cards dealt to the player

        Returns:
            A new PlayerState with no tickets and no routes
        """
        if len(initial_cards) != constants.INITIAL_CARDS_COUNT:
            raise ValueError(
                f"Initial cards must be {constants.INITIAL_CARDS_COUNT}, got {len(initial_cards)}"
            )

        return cls(
            ticket_count=0,
            card_count=len(initial_cards),
            routes=(),
            _tickets=SortedBag(),
            _cards=initial_cards,
        )

    def tickets(self) -> SortedBag[Ticket]:
        """Return the player's tickets."""
        return self._tickets

    def cards(self) -> SortedBag[Card]:
        """Return the player's cards."""
        return self._cards

    def with_added_tickets(self, tickets: SortedBag[Ticket]) -> PlayerState:
        """Return a new state with added tickets."""
        new_tickets = self._tickets.union(tickets)
        return PlayerState(
            ticket_count=len(new_tickets),
            card_count=self.card_count,
            routes=self.routes,
            _tickets=new_tickets,
            _cards=self._cards,
        )

    def with_added_card(self, card: Card) -> PlayerState:
        """Return a new state with one added card."""
        return self.with_added_cards(SortedBag.of(card))

    def with_added_cards(self, cards: SortedBag[Card]) -> PlayerState:
        """Return a new state with added cards."""
        new_cards = self._cards.union(cards)
        return PlayerState(
            ticket_count=self.ticket_count,
            card_count=len(new_cards),
            routes=self.routes,
            _tickets=self._tickets,
            _cards=new_cards,
        )

    def can_claim_route(self, route: Route) -> bool:
        """
        Check if the player can claim the given route.

        Player needs:
        - Enough remaining cars
        - Valid card combinations to claim the route
        """
        if self.car_count() < route.length:
            return False

        # Check if any valid claim card combination is available
        return len(self.possible_claim_cards(route)) > 0

    def possible_claim_cards(self, route: Route) -> List[SortedBag[Card]]:
        """
        Return all possible card combinations the player can use to claim the route.

        Only returns combinations the player actually has cards for.
        """
        result: List[SortedBag[Card]] = []
        for option in route.possible_claim_cards():
            if self._cards.contains_bag(option):
                result.append(option)
        return result

    def possible_additional_cards(
        self,
        additional_count: int,
        initial_cards: SortedBag[Card],
        drawn_cards: SortedBag[Card],
    ) -> List[SortedBag[Card]]:
        """
        Return all possible additional card combinations for a tunnel claim.

        Args:
            additional_count: Number of additional cards needed
            initial_cards: Cards already played for the initial claim
            drawn_cards: The 3 cards drawn from the deck

        Returns:
            List of possible additional card combinations
        """
        if additional_count < 1 or additional_count > constants.ADDITIONAL_TUNNEL_CARDS:
            raise ValueError(f"Invalid additional count: {additional_count}")

        # Remaining cards after playing initial cards
        remaining = self._cards.difference(initial_cards)

        # Determine which card types are valid for additional cards:
        # - Locomotives are always valid
        # - Wagon cards of the same color as used in initial_cards
        claim_color: Optional[Card] = None
        for card in initial_cards:
            if card != Card.LOCOMOTIVE:
                claim_color = card
                break

        # Collect usable cards
        usable_cards = SortedBag.of_count(remaining.count_of(Card.LOCOMOTIVE), Card.LOCOMOTIVE)
        if claim_color is not None:
            usable_cards = usable_cards.union(
                SortedBag.of_count(remaining.count_of(claim_color), claim_color)
            )

        # Generate all subsets of the required size
        result: List[SortedBag[Card]] = []
        for subset in usable_cards.subsets_of_size(additional_count):
            result.append(subset)

        # Sort by number of locomotives (ascending) - prefer using fewer locomotives
        result.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))

        return result

    def with_claimed_route(self, route: Route, claim_cards: SortedBag[Card]) -> PlayerState:
        """
        Return a new state with the route claimed and cards used.

        Args:
            route: The route to claim
            claim_cards: The cards used to claim it

        Returns:
            A new PlayerState
        """
        new_cards = self._cards.difference(claim_cards)
        new_routes = self.routes + (route,)

        return PlayerState(
            ticket_count=self.ticket_count,
            card_count=len(new_cards),
            routes=new_routes,
            _tickets=self._tickets,
            _cards=new_cards,
        )

    def ticket_points(self) -> int:
        """
        Calculate points from tickets.

        Returns positive points for completed tickets, negative for incomplete.
        """
        # Build connectivity from player's routes
        builder = StationPartitionBuilder(ch_map.STATION_COUNT)
        for route in self.routes:
            builder.connect(route.station1, route.station2)
        connectivity = builder.build()

        # Sum ticket points
        total = 0
        for ticket in self._tickets:
            total += ticket.points(connectivity)

        return total

    def final_points(self) -> int:
        """Calculate final score: claim points + ticket points."""
        return self.claim_points() + self.ticket_points()
