"""Deck - A generic immutable shuffled deck."""

from __future__ import annotations
from typing import TypeVar, Generic, List
import random as rng_module
from .sorted_bag import SortedBag

T = TypeVar('T')


class Deck(Generic[T]):
    """
    An immutable shuffled deck of cards (or any comparable elements).

    The deck maintains a fixed order established at creation time.
    All operations that remove cards return new Deck instances.
    """

    __slots__ = ('_cards',)

    def __init__(self, cards: List[T]):
        """
        Private constructor. Use factory method `of()` instead.

        Args:
            cards: List of cards in order (top card first)
        """
        self._cards: tuple = tuple(cards)

    @classmethod
    def of(cls, cards: SortedBag[T], rng: rng_module.Random) -> Deck[T]:
        """
        Create a new shuffled deck from the given cards.

        Args:
            cards: SortedBag of cards to shuffle
            rng: Random number generator for shuffling

        Returns:
            A new Deck with the cards in random order
        """
        card_list = list(cards)
        rng.shuffle(card_list)
        return cls(card_list)

    def size(self) -> int:
        """Return the number of cards in the deck."""
        return len(self._cards)

    def is_empty(self) -> bool:
        """Return True if the deck has no cards."""
        return len(self._cards) == 0

    def top_card(self) -> T:
        """
        Return the top card of the deck.

        Raises:
            IndexError: If the deck is empty
        """
        if self.is_empty():
            raise IndexError("Cannot get top card of empty deck")
        return self._cards[0]

    def without_top_card(self) -> Deck[T]:
        """
        Return a new deck without the top card.

        Raises:
            IndexError: If the deck is empty
        """
        if self.is_empty():
            raise IndexError("Cannot remove top card from empty deck")
        return Deck(list(self._cards[1:]))

    def top_cards(self, count: int) -> SortedBag[T]:
        """
        Return the top 'count' cards as a SortedBag.

        Args:
            count: Number of cards to take (0 <= count <= size)

        Raises:
            ValueError: If count is negative or greater than deck size
        """
        if count < 0 or count > len(self._cards):
            raise ValueError(f"Invalid count {count} for deck of size {len(self._cards)}")
        return SortedBag.from_iterable(self._cards[:count])

    def without_top_cards(self, count: int) -> Deck[T]:
        """
        Return a new deck without the top 'count' cards.

        Args:
            count: Number of cards to remove (0 <= count <= size)

        Raises:
            ValueError: If count is negative or greater than deck size
        """
        if count < 0 or count > len(self._cards):
            raise ValueError(f"Invalid count {count} for deck of size {len(self._cards)}")
        return Deck(list(self._cards[count:]))

    def __len__(self) -> int:
        """Return the number of cards in the deck."""
        return len(self._cards)

    def __repr__(self) -> str:
        """Return a string representation."""
        return f"Deck({len(self._cards)} cards)"
