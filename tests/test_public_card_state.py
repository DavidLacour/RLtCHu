"""Tests for the PublicCardState class - ported from Java PublicCardStateTest.java"""

import pytest
import random
from tchu.game.public_card_state import PublicCardState
from tchu.game.card import Card


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021

FACE_UP_CARDS = [Card.BLUE, Card.BLACK, Card.ORANGE, Card.ORANGE, Card.RED]


class TestPublicCardState:
    """Tests for the PublicCardState class."""

    def test_public_card_state_constructor_fails_with_invalid_number_of_face_up_cards(self):
        """Test that constructor fails with wrong number of face-up cards."""
        for i in range(10):
            if i == len(FACE_UP_CARDS):
                continue
            face_up_cards = [Card.BLACK] * i
            with pytest.raises(ValueError):
                PublicCardState(face_up_cards, 0, 0)

    def test_constructor_fails_with_negative_deck_or_discards_size(self):
        """Test that constructor fails with negative deck or discard size."""
        with pytest.raises(ValueError):
            PublicCardState(FACE_UP_CARDS, -1, 0)
        with pytest.raises(ValueError):
            PublicCardState(FACE_UP_CARDS, 0, -1)

    def test_constructor_copies_face_up_cards(self):
        """Test that constructor makes a copy of face-up cards."""
        face_up_cards = list(FACE_UP_CARDS)
        card_state = PublicCardState(face_up_cards, 0, 0)
        face_up_cards.clear()
        # Note: face_up_cards is stored as tuple for immutability
        assert list(card_state.face_up_cards) == FACE_UP_CARDS

    def test_total_size_returns_total_size(self):
        """Test that total_size returns the sum of all card locations."""
        for i in range(10):
            for j in range(10):
                card_state = PublicCardState(FACE_UP_CARDS, i, j)
                expected_total = i + j + len(FACE_UP_CARDS)
                assert card_state.total_size == expected_total

    def test_face_up_card_fails_with_invalid_slot_index(self):
        """Test that face_up_card fails with invalid slot index."""
        card_state = PublicCardState(FACE_UP_CARDS, 0, 0)
        for i in range(-20, 0):
            with pytest.raises(IndexError):
                card_state.face_up_card(i)
        for i in range(6, 21):
            with pytest.raises(IndexError):
                card_state.face_up_card(i)

    def test_face_up_card_returns_correct_card(self):
        """Test that face_up_card returns the correct card for each slot."""
        rng = random.Random(RANDOM_SEED)
        for i in range(RANDOM_ITERATIONS):
            cards = list(Card)
            rng.shuffle(cards)
            face_up_cards = cards[:5]
            card_state = PublicCardState(face_up_cards, 0, 0)
            for j in range(len(face_up_cards)):
                assert card_state.face_up_card(j) == face_up_cards[j]

    def test_deck_size_returns_deck_size(self):
        """Test that deck_size returns the deck size."""
        for i in range(100):
            card_state = PublicCardState(FACE_UP_CARDS, i, i + 1)
            assert card_state.deck_size == i

    def test_is_deck_empty_returns_true_only_when_deck_empty(self):
        """Test that is_deck_empty returns True only when deck is empty."""
        assert PublicCardState(FACE_UP_CARDS, 0, 1).is_deck_empty
        for i in range(100):
            card_state = PublicCardState(FACE_UP_CARDS, i + 1, i)
            assert not card_state.is_deck_empty

    def test_discards_size_returns_discards_size(self):
        """Test that discards_size returns the discard pile size."""
        for i in range(100):
            card_state = PublicCardState(FACE_UP_CARDS, i + 1, i)
            assert card_state.discards_size == i
