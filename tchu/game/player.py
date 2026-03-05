"""Player protocol and turn kinds for tCHu."""

from __future__ import annotations
from enum import Enum, unique
from typing import Protocol, Dict, List, TYPE_CHECKING

if TYPE_CHECKING:
    from .player_id import PlayerId
    from .public_game_state import PublicGameState
    from .player_state import PlayerState
    from .ticket import Ticket
    from .card import Card
    from .route import Route
    from .sorted_bag import SortedBag


@unique
class TurnKind(Enum):
    """The three possible actions a player can take on their turn."""

    DRAW_TICKETS = "DRAW_TICKETS"
    DRAW_CARDS = "DRAW_CARDS"
    CLAIM_ROUTE = "CLAIM_ROUTE"


class Player(Protocol):
    """
    Protocol defining the interface for a tCHu player.

    This can be implemented by:
    - A graphical player (human playing via GUI)
    - A remote player (connected over network)
    - An AI player (automated decision making)
    """

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        """
        Initialize the player with their ID and all player names.

        Called once at the start of the game.

        Args:
            own_id: This player's ID
            player_names: Mapping of player IDs to names
        """
        ...

    def receive_info(self, info: str) -> None:
        """
        Receive an informational message about the game.

        Args:
            info: A message describing a game event
        """
        ...

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        """
        Update the player with the current game state.

        Called whenever the game state changes.

        Args:
            new_state: The public game state
            own_state: This player's complete state
        """
        ...

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        """
        Provide the initial tickets for the player to choose from.

        Args:
            tickets: The tickets to choose from (typically 5)
        """
        ...

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        """
        Choose which initial tickets to keep.

        Returns:
            The tickets the player wants to keep (at least 3)
        """
        ...

    def next_turn(self) -> TurnKind:
        """
        Choose what action to take this turn.

        Returns:
            The type of action to perform
        """
        ...

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        """
        Choose which tickets to keep when drawing tickets mid-game.

        Args:
            options: The tickets drawn (typically 3)

        Returns:
            The tickets to keep (at least 1)
        """
        ...

    def draw_slot(self) -> int:
        """
        Choose which card slot to draw from.

        Returns:
            Slot index 0-4 for face-up cards, or DECK_SLOT (-1) for the deck
        """
        ...

    def claimed_route(self) -> Route:
        """
        Choose which route to claim.

        Returns:
            The route to claim
        """
        ...

    def initial_claim_cards(self) -> SortedBag[Card]:
        """
        Choose the initial cards to use for claiming the route.

        Returns:
            The cards to play
        """
        ...

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        """
        Choose additional cards for a tunnel claim, or abandon.

        Args:
            options: Valid card combinations to choose from

        Returns:
            The chosen cards, or empty bag to abandon the claim
        """
        ...
