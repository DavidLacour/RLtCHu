"""Tests for the Color enum - ported from Java ColorTest.java"""

import pytest
from tchu.game.color import Color


class TestColor:
    """Tests for the Color enum."""

    def test_color_all_is_defined_correctly(self):
        """Test that Color.ALL contains all 8 colors in the expected order."""
        expected = [
            Color.BLACK, Color.VIOLET, Color.BLUE, Color.GREEN,
            Color.YELLOW, Color.ORANGE, Color.RED, Color.WHITE
        ]
        assert list(Color) == expected

    def test_color_count_is_defined_correctly(self):
        """Test that there are exactly 8 colors."""
        assert len(Color) == 8
