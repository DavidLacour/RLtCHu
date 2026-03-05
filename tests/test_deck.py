"""Tests for the Deck class - ported from Java DeckTest.java"""

import pytest
import random
from tchu.game.deck import Deck
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021


def list_of_size(size: int) -> list:
    """Create a list of integers from 0 to size-1."""
    return list(range(size))


def deck_to_list(deck: Deck) -> list:
    """Convert a deck to a list by popping all cards."""
    result = []
    current = deck
    while not current.is_empty():
        result.append(current.top_card())
        current = current.without_top_card()
    return result


class TestDeck:
    """Tests for the Deck class."""

    def test_deck_of_shuffles_deck(self):
        """Test that Deck.of() shuffles the deck."""
        cards = list_of_size(100)
        cards_bag = SortedBag.from_iterable(cards)
        for i in range(RANDOM_ITERATIONS):
            rng = random.Random(i)
            deck = Deck.of(cards_bag, rng)
            deck_list = deck_to_list(deck)
            # The shuffled deck should not equal the sorted list
            # (extremely unlikely with 100 elements)
            assert deck_list != cards

            # But when sorted, should contain same elements
            assert sorted(deck_list) == cards

    def test_deck_size_returns_size(self):
        """Test that size() returns the deck size."""
        for size in range(100):
            rng = random.Random(size)
            deck = Deck.of(SortedBag.from_iterable(list_of_size(size)), rng)
            assert deck.size() == size

    def test_deck_is_empty_returns_true_only_when_deck_is_empty(self):
        """Test that is_empty() returns True only when deck is empty."""
        for size in range(10):
            rng = random.Random(size)
            deck = Deck.of(SortedBag.from_iterable(list_of_size(size)), rng)
            assert deck.is_empty() == (size == 0)

    def test_deck_top_card_fails_with_empty_deck(self):
        """Test that top_card() fails on empty deck."""
        deck = Deck.of(SortedBag(), random.Random(2021))
        with pytest.raises(IndexError):
            deck.top_card()

    def test_deck_top_card_returns_top_card(self):
        """Test that top_card() returns the top card."""
        card = "card"
        deck = Deck.of(SortedBag.of_count(10, card), random.Random(2021))
        assert deck.top_card() == card

    def test_deck_without_top_card_fails_with_empty_deck(self):
        """Test that without_top_card() fails on empty deck."""
        deck = Deck.of(SortedBag(), random.Random(2021))
        with pytest.raises(IndexError):
            deck.without_top_card()

    def test_deck_without_top_card_removes_top_card(self):
        """Test that without_top_card() removes the top card."""
        cards = SortedBag.from_iterable(list_of_size(50))
        deck = Deck.of(cards, random.Random(RANDOM_SEED))
        actual_cards = {}
        while not deck.is_empty():
            card = deck.top_card()
            actual_cards[card] = actual_cards.get(card, 0) + 1
            deck = deck.without_top_card()
        assert SortedBag(actual_cards) == cards

    def test_deck_top_cards_fails_with_too_small_deck(self):
        """Test that top_cards() fails when count > deck size."""
        rng = random.Random(RANDOM_SEED)
        for deck_size in range(20):
            deck = Deck.of(SortedBag.of_count(deck_size, "card"), rng)
            with pytest.raises(ValueError):
                deck.top_cards(deck_size + 1)

    def test_deck_top_cards_returns_top_cards(self):
        """Test that top_cards() returns the specified number of cards."""
        rng = random.Random(RANDOM_SEED)
        for deck_size in range(20):
            cards = SortedBag.of_count(deck_size, "card")
            deck = Deck.of(cards, rng)
            assert deck.top_cards(deck_size) == cards

    def test_deck_without_top_cards_removes_top_cards(self):
        """Test that without_top_cards() removes the specified cards."""
        cards = SortedBag.from_iterable(list_of_size((1 << 8) - 1))  # 255 cards
        deck = Deck.of(cards, random.Random(RANDOM_SEED))
        actual_cards = {}
        for i in range(8):
            count = 1 << i  # 1, 2, 4, 8, 16, 32, 64, 128
            top = deck.top_cards(count)
            for card in top:
                actual_cards[card] = actual_cards.get(card, 0) + 1
            deck = deck.without_top_cards(count)
        assert deck.is_empty()
        assert SortedBag(actual_cards) == cards

    def test_deck_without_top_cards_fails_with_negative_count(self):
        """Test that without_top_cards() fails with negative count."""
        deck = Deck.of(SortedBag.of_count(10, "card"), random.Random(2021))
        with pytest.raises(ValueError):
            deck.without_top_cards(-1)
