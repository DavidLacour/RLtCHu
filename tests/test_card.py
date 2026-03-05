"""Tests for the Card enum - ported from Java CardTest.java"""

import pytest
from tchu.game.card import Card
from tchu.game.color import Color


class TestCard:
    """Tests for the Card enum."""

    def test_card_all_is_defined_correctly(self):
        """Test that Card.ALL contains all 9 cards in the expected order."""
        expected = [
            Card.BLACK, Card.VIOLET, Card.BLUE, Card.GREEN,
            Card.YELLOW, Card.ORANGE, Card.RED, Card.WHITE, Card.LOCOMOTIVE
        ]
        assert list(Card) == expected

    def test_card_count_is_defined_correctly(self):
        """Test that there are exactly 9 cards."""
        assert len(Card) == 9

    def test_card_of_returns_correct_card(self):
        """Test that Card.of() returns the correct card for each color."""
        assert Card.of(Color.BLACK) == Card.BLACK
        assert Card.of(Color.VIOLET) == Card.VIOLET
        assert Card.of(Color.BLUE) == Card.BLUE
        assert Card.of(Color.GREEN) == Card.GREEN
        assert Card.of(Color.YELLOW) == Card.YELLOW
        assert Card.of(Color.ORANGE) == Card.ORANGE
        assert Card.of(Color.RED) == Card.RED
        assert Card.of(Color.WHITE) == Card.WHITE

    def test_card_color_returns_correct_color(self):
        """Test that card.color returns the correct color for car cards."""
        assert Card.BLACK.color == Color.BLACK
        assert Card.VIOLET.color == Color.VIOLET
        assert Card.BLUE.color == Color.BLUE
        assert Card.GREEN.color == Color.GREEN
        assert Card.YELLOW.color == Color.YELLOW
        assert Card.ORANGE.color == Color.ORANGE
        assert Card.RED.color == Color.RED
        assert Card.WHITE.color == Color.WHITE

    def test_locomotive_has_no_color(self):
        """Test that locomotive has None as color."""
        assert Card.LOCOMOTIVE.color is None

    def test_cards_are_cars_or_locomotives(self):
        """Test that each card is correctly identified as car or locomotive."""
        for card in Card:
            if card == Card.LOCOMOTIVE:
                assert card.color is None
            else:
                assert card.color is not None
