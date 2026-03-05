"""Tests for the CardState class - ported from Java CardStateTest.java"""

import pytest
import random
from tchu.game.card_state import CardState
from tchu.game.card import Card
from tchu.game.deck import Deck
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021
FACE_UP_CARDS_COUNT = 5


def all_cards() -> SortedBag:
    """Create a sorted bag with all game cards (14 locomotives + 12 of each color)."""
    cards_builder = {}
    cards_builder[Card.LOCOMOTIVE] = 14
    for card in Card.CARS:
        cards_builder[card] = 12
    return SortedBag(cards_builder)


class TestCardState:
    """Tests for the CardState class."""

    def test_card_state_of_fails_if_deck_is_too_small(self):
        """Test that CardState.of fails if deck has fewer than 5 cards."""
        for i in range(FACE_UP_CARDS_COUNT):
            deck = Deck.of(SortedBag.of_count(i, Card.RED), random.Random(i))
            with pytest.raises(ValueError):
                CardState.of(deck)

    def test_card_state_of_correctly_draws_face_up_cards(self):
        """Test that CardState.of correctly draws face-up cards from deck."""
        cards = all_cards()

        for i in range(10):
            deck = Deck.of(cards, random.Random(i))

            # Get top 5 cards from deck manually
            top5 = []
            deck1 = deck
            for j in range(5):
                top5.append(deck1.top_card())
                deck1 = deck1.without_top_card()

            card_state = CardState.of(deck)
            face_up_cards = list(card_state.face_up_cards)

            # Sort the cards for comparison
            top5_sorted = sorted(top5, key=lambda c: (c.name,))
            face_up_sorted = sorted(face_up_cards, key=lambda c: (c.name,))

            assert top5_sorted == face_up_sorted
            assert card_state.deck_size == deck.size() - 5
            assert card_state.discards_size == 0

    def test_card_state_with_drawn_face_up_card_correctly_replaces_it(self):
        """Test that with_drawn_face_up_card correctly replaces face-up card."""
        cards = all_cards()

        for i in range(10):
            deck = Deck.of(cards, random.Random(-i))

            # Get the next 5 cards after the initial face-up cards
            deck1 = deck.without_top_cards(5)
            next5 = []
            for j in range(5):
                next5.append(deck1.top_card())
                deck1 = deck1.without_top_card()

            card_state = CardState.of(deck)
            next5_iter = iter(next5)

            # Shuffle slot order
            slots = [0, 1, 2, 3, 4]
            random.Random(i * i).shuffle(slots)

            for slot in slots:
                card_state = card_state.with_drawn_face_up_card(slot)
                assert card_state.face_up_card(slot) == next(next5_iter)

    def test_card_state_top_deck_card_fails_with_empty_deck(self):
        """Test that top_deck_card fails when deck is empty."""
        # Create card state with exactly 5 cards (all become face-up, deck is empty)
        card_state = CardState.of(
            Deck.of(SortedBag.of_count(5, Card.ORANGE), random.Random(RANDOM_SEED))
        )
        # Deck should be empty after face-up cards are drawn
        assert card_state.is_deck_empty
        with pytest.raises((ValueError, IndexError)):
            card_state.top_deck_card()

    def test_card_state_top_deck_card_returns_top_deck_card(self):
        """Test that top_deck_card returns the top card of the deck."""
        cards = all_cards()
        for i in range(10):
            deck = Deck.of(cards, random.Random((i + 35) * 7))
            top_deck_card = deck.without_top_cards(5).top_card()
            card_state = CardState.of(deck)
            assert card_state.top_deck_card() == top_deck_card

    def test_card_state_without_top_deck_card_fails_with_empty_deck(self):
        """Test that without_top_deck_card fails when deck is empty."""
        card_state = CardState.of(
            Deck.of(SortedBag.of_count(5, Card.ORANGE), random.Random(RANDOM_SEED))
        )
        assert card_state.is_deck_empty
        with pytest.raises((ValueError, IndexError)):
            card_state.without_top_deck_card()

    def test_card_state_without_top_deck_card_works(self):
        """Test that without_top_deck_card correctly removes cards."""
        cards = all_cards()

        for i in range(10):
            deck = Deck.of(cards, random.Random(2021 - i))

            # Get expected cards from deck after removing face-up cards
            expected_cards = []
            deck1 = deck.without_top_cards(5)
            while not deck1.is_empty():
                expected_cards.append(deck1.top_card())
                deck1 = deck1.without_top_card()

            # Get actual cards from card state
            actual_cards = []
            card_state = CardState.of(deck)
            while not card_state.is_deck_empty:
                actual_cards.append(card_state.top_deck_card())
                card_state = card_state.without_top_deck_card()

            assert expected_cards == actual_cards

    def test_card_state_with_deck_recreated_from_discards_fails_when_deck_not_empty(self):
        """Test that with_deck_recreated_from_discards fails when deck is not empty."""
        deck = Deck.of(SortedBag.of_count(6, Card.RED), random.Random(RANDOM_SEED))
        card_state = CardState.of(deck)
        # Deck has 1 card (6 - 5 face-up = 1)
        assert not card_state.is_deck_empty
        with pytest.raises(ValueError):
            card_state.with_deck_recreated_from_discards(random.Random(RANDOM_SEED))

    def test_card_state_with_deck_recreated_from_discards_works_with_empty_discards(self):
        """Test with_deck_recreated_from_discards with empty discards."""
        deck = Deck.of(
            SortedBag.of_count(FACE_UP_CARDS_COUNT, Card.RED),
            random.Random(RANDOM_SEED)
        )
        card_state = CardState.of(deck)
        card_state1 = card_state.with_deck_recreated_from_discards(random.Random(RANDOM_SEED))
        assert card_state1.deck_size == 0
        assert card_state1.discards_size == 0

    def test_card_state_with_deck_recreated_from_discards_works_with_non_empty_discards(self):
        """Test with_deck_recreated_from_discards with non-empty discards."""
        deck = Deck.of(
            SortedBag.of_count(FACE_UP_CARDS_COUNT, Card.RED),
            random.Random(RANDOM_SEED)
        )
        discards_count = 10
        discards = SortedBag.of_count(discards_count, Card.BLUE)
        card_state = CardState.of(deck)
        card_state = card_state.with_more_discarded_cards(discards)
        card_state = card_state.with_deck_recreated_from_discards(random.Random(RANDOM_SEED))

        assert card_state.deck_size == discards_count

        # Extract all cards from deck
        deck_cards = {}
        for i in range(discards_count):
            top_deck_card = card_state.top_deck_card()
            deck_cards[top_deck_card] = deck_cards.get(top_deck_card, 0) + 1
            card_state = card_state.without_top_deck_card()

        assert card_state.is_deck_empty
        assert SortedBag(deck_cards) == discards

    def test_card_state_with_more_discarded_cards_works(self):
        """Test that with_more_discarded_cards correctly accumulates discards."""
        rng = random.Random(RANDOM_SEED)
        deck = Deck.of(
            SortedBag.of_count(FACE_UP_CARDS_COUNT, Card.RED),
            random.Random(RANDOM_SEED)
        )
        expected_deck_builder = {}
        card_state = CardState.of(deck)

        # Add random amounts of each card to discards
        for card in list(Card):
            count = rng.randint(0, 11)
            discards = SortedBag.of_count(count, card)
            card_state = card_state.with_more_discarded_cards(discards)
            expected_deck_builder[card] = expected_deck_builder.get(card, 0) + count

        # Recreate deck from discards
        card_state = card_state.with_deck_recreated_from_discards(random.Random(rng.randint(0, 2**32 - 1)))
        expected_deck = SortedBag(expected_deck_builder)

        # Extract all cards from deck
        actual_deck_builder = {}
        for i in range(len(expected_deck)):
            top_deck_card = card_state.top_deck_card()
            actual_deck_builder[top_deck_card] = actual_deck_builder.get(top_deck_card, 0) + 1
            card_state = card_state.without_top_deck_card()

        assert card_state.is_deck_empty
        assert SortedBag(actual_deck_builder) == expected_deck
