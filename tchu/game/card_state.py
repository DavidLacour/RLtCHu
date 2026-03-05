"""CardState - Complete card state including private deck and discards."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, TYPE_CHECKING
import random

from .public_card_state import PublicCardState
from .card import Card
from .deck import Deck
from .sorted_bag import SortedBag
from . import constants

if TYPE_CHECKING:
    pass


@dataclass(frozen=True, slots=True)
class CardState(PublicCardState):
    """
    Complete card state including the actual deck and discard pile contents.

    Extends PublicCardState with:
    - The actual deck of cards
    - The actual discard pile
    """

    _deck: Deck  # The deck (hidden from public view)
    _discards: SortedBag  # The discard pile

    def __post_init__(self):
        """Validate state after initialization."""
        # Validate face-up cards
        if len(self.face_up_cards) != constants.FACE_UP_CARDS_COUNT:
            raise ValueError(
                f"Must have exactly {constants.FACE_UP_CARDS_COUNT} face-up cards, "
                f"got {len(self.face_up_cards)}"
            )
        # Verify consistency
        if self._deck.size() != self.deck_size:
            raise ValueError(
                f"Deck size mismatch: property says {self.deck_size}, "
                f"actual deck has {self._deck.size()}"
            )
        if len(self._discards) != self.discards_size:
            raise ValueError(
                f"Discards size mismatch: property says {self.discards_size}, "
                f"actual discards has {len(self._discards)}"
            )

    @classmethod
    def of(cls, deck: Deck[Card]) -> CardState:
        """
        Create an initial CardState from a shuffled deck.

        Takes the top 5 cards as face-up cards.

        Args:
            deck: A shuffled deck of all cards

        Returns:
            A new CardState

        Raises:
            ValueError: If deck has fewer than 5 cards
        """
        if deck.size() < constants.FACE_UP_CARDS_COUNT:
            raise ValueError(
                f"Deck must have at least {constants.FACE_UP_CARDS_COUNT} cards, "
                f"got {deck.size()}"
            )

        face_up = list(deck.top_cards(constants.FACE_UP_CARDS_COUNT))
        remaining_deck = deck.without_top_cards(constants.FACE_UP_CARDS_COUNT)

        return cls(
            face_up_cards=tuple(face_up),
            deck_size=remaining_deck.size(),
            discards_size=0,
            _deck=remaining_deck,
            _discards=SortedBag(),
        )

    def top_deck_card(self) -> Card:
        """
        Return the top card of the deck.

        Raises:
            IndexError: If deck is empty
        """
        return self._deck.top_card()

    def without_top_deck_card(self) -> CardState:
        """
        Return a new CardState with the top deck card removed.

        Raises:
            IndexError: If deck is empty
        """
        new_deck = self._deck.without_top_card()
        return CardState(
            face_up_cards=self.face_up_cards,
            deck_size=new_deck.size(),
            discards_size=self.discards_size,
            _deck=new_deck,
            _discards=self._discards,
        )

    def with_drawn_face_up_card(self, slot: int) -> CardState:
        """
        Return a new CardState with a face-up card replaced by the top deck card.

        Args:
            slot: The face-up card slot (0-4)

        Returns:
            A new CardState

        Raises:
            IndexError: If slot is invalid or deck is empty
        """
        if slot < 0 or slot >= constants.FACE_UP_CARDS_COUNT:
            raise IndexError(f"Slot must be 0-{constants.FACE_UP_CARDS_COUNT - 1}, got {slot}")
        if self.is_deck_empty:
            raise IndexError("Cannot draw face-up card when deck is empty")

        # Replace face-up card with top deck card
        new_face_up = list(self.face_up_cards)
        new_face_up[slot] = self._deck.top_card()
        new_deck = self._deck.without_top_card()

        return CardState(
            face_up_cards=tuple(new_face_up),
            deck_size=new_deck.size(),
            discards_size=self.discards_size,
            _deck=new_deck,
            _discards=self._discards,
        )

    def with_deck_recreated_from_discards(self, rng: random.Random) -> CardState:
        """
        Return a new CardState with the deck recreated from shuffled discards.

        Args:
            rng: Random number generator for shuffling

        Returns:
            A new CardState

        Raises:
            ValueError: If deck is not empty
        """
        if not self.is_deck_empty:
            raise ValueError("Cannot recreate deck when it is not empty")

        new_deck = Deck.of(self._discards, rng)

        return CardState(
            face_up_cards=self.face_up_cards,
            deck_size=new_deck.size(),
            discards_size=0,
            _deck=new_deck,
            _discards=SortedBag(),
        )

    def with_more_discarded_cards(self, cards: SortedBag[Card]) -> CardState:
        """
        Return a new CardState with additional cards in the discard pile.

        Args:
            cards: Cards to add to discards

        Returns:
            A new CardState
        """
        new_discards = self._discards.union(cards)

        return CardState(
            face_up_cards=self.face_up_cards,
            deck_size=self.deck_size,
            discards_size=len(new_discards),
            _deck=self._deck,
            _discards=new_discards,
        )
