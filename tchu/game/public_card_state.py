"""PublicCardState - Public information about cards not in players' hands."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List

from .card import Card
from . import constants


@dataclass(frozen=True, slots=True)
class PublicCardState:
    """
    Public information about cards not held by players.

    This includes:
    - The 5 face-up cards
    - The number of cards in the deck
    - The number of cards in the discard pile

    This class does not reveal the actual contents of the deck or discard pile.
    """

    face_up_cards: tuple  # tuple[Card, ...] - the 5 visible cards
    deck_size: int
    discards_size: int

    def __post_init__(self):
        """Validate state after initialization."""
        # Convert face_up_cards to tuple if it's a list (to make a defensive copy)
        if not isinstance(self.face_up_cards, tuple):
            object.__setattr__(self, 'face_up_cards', tuple(self.face_up_cards))
        if len(self.face_up_cards) != constants.FACE_UP_CARDS_COUNT:
            raise ValueError(
                f"Must have exactly {constants.FACE_UP_CARDS_COUNT} face-up cards, "
                f"got {len(self.face_up_cards)}"
            )
        if self.deck_size < 0:
            raise ValueError(f"Deck size must be non-negative, got {self.deck_size}")
        if self.discards_size < 0:
            raise ValueError(f"Discards size must be non-negative, got {self.discards_size}")

    @classmethod
    def create(cls, face_up_cards: List[Card], deck_size: int, discards_size: int) -> PublicCardState:
        """Create a PublicCardState from a list of face-up cards."""
        return cls(tuple(face_up_cards), deck_size, discards_size)

    def face_up_card(self, slot: int) -> Card:
        """
        Return the face-up card at the given slot.

        Args:
            slot: Slot index (0-4)

        Returns:
            The card at that slot

        Raises:
            IndexError: If slot is out of range
        """
        if slot < 0 or slot >= constants.FACE_UP_CARDS_COUNT:
            raise IndexError(f"Slot must be 0-{constants.FACE_UP_CARDS_COUNT - 1}, got {slot}")
        return self.face_up_cards[slot]

    @property
    def is_deck_empty(self) -> bool:
        """Return True if the deck has no cards."""
        return self.deck_size == 0

    @property
    def total_size(self) -> int:
        """Return the total number of cards (face-up + deck + discards)."""
        return constants.FACE_UP_CARDS_COUNT + self.deck_size + self.discards_size

    def __repr__(self) -> str:
        """Return a string representation."""
        return (
            f"PublicCardState(face_up={[c.name for c in self.face_up_cards]}, "
            f"deck={self.deck_size}, discards={self.discards_size})"
        )
