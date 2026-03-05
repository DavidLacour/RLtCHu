"""PublicGameState - Public information about the game state."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional

from .player_id import PlayerId, COUNT as PLAYER_COUNT
from .public_card_state import PublicCardState
from .public_player_state import PublicPlayerState
from .route import Route
from . import constants


@dataclass(frozen=True, slots=True)
class PublicGameState:
    """
    Public information about the current game state.

    This includes:
    - Number of tickets remaining in the deck
    - Public card state (face-up cards, deck/discard sizes)
    - Current player
    - Public state of both players
    - Last player (who triggered end game, if applicable)
    """

    tickets_count: int
    card_state: PublicCardState
    current_player_id: PlayerId
    player_states: tuple  # tuple[PublicPlayerState, PublicPlayerState] indexed by PlayerId.value - 1
    last_player: Optional[PlayerId]

    def __post_init__(self):
        """Validate state after initialization."""
        if self.tickets_count < 0:
            raise ValueError(f"Tickets count must be non-negative, got {self.tickets_count}")
        if len(self.player_states) != PLAYER_COUNT:
            raise ValueError(f"Must have {PLAYER_COUNT} player states")

    @classmethod
    def create(
        cls,
        tickets_count: int,
        card_state: PublicCardState,
        current_player_id: PlayerId,
        player_state_1: PublicPlayerState,
        player_state_2: PublicPlayerState,
        last_player: Optional[PlayerId] = None,
    ) -> PublicGameState:
        """Create a PublicGameState from components."""
        return cls(
            tickets_count=tickets_count,
            card_state=card_state,
            current_player_id=current_player_id,
            player_states=(player_state_1, player_state_2),
            last_player=last_player,
        )

    def player_state(self, player_id: PlayerId) -> PublicPlayerState:
        """Return the public state of the given player."""
        return self.player_states[player_id.value - 1]

    def current_player_state(self) -> PublicPlayerState:
        """Return the current player's public state."""
        return self.player_state(self.current_player_id)

    def can_draw_tickets(self) -> bool:
        """Return True if tickets can be drawn."""
        return self.tickets_count >= constants.IN_GAME_TICKETS_COUNT

    def can_draw_cards(self) -> bool:
        """Return True if cards can be drawn (deck + discards >= 5)."""
        return (
            self.card_state.deck_size + self.card_state.discards_size
            >= constants.FACE_UP_CARDS_COUNT
        )

    def claimed_routes(self) -> List[Route]:
        """Return all routes claimed by any player."""
        result: List[Route] = []
        for ps in self.player_states:
            result.extend(ps.routes)
        return result

    def __repr__(self) -> str:
        """Return a string representation."""
        return (
            f"PublicGameState(tickets={self.tickets_count}, "
            f"current={self.current_player_id.name}, "
            f"last={self.last_player.name if self.last_player else None})"
        )
