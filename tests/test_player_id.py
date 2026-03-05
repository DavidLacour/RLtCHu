"""Tests for the PlayerId enum - ported from Java PlayerIdTest.java"""

import pytest
from tchu.game.player_id import PlayerId


class TestPlayerId:
    """Tests for the PlayerId enum."""

    def test_player_id_all_is_defined_correctly(self):
        """Test that PlayerId.ALL contains PLAYER_1 and PLAYER_2."""
        expected = [PlayerId.PLAYER_1, PlayerId.PLAYER_2]
        assert list(PlayerId) == expected

    def test_player_id_count_is_defined_correctly(self):
        """Test that there are exactly 2 players."""
        assert len(PlayerId) == 2

    def test_player_id_next_returns_correct_player(self):
        """Test that next() returns the correct player."""
        assert PlayerId.PLAYER_1.next() == PlayerId.PLAYER_2
        assert PlayerId.PLAYER_2.next() == PlayerId.PLAYER_1
