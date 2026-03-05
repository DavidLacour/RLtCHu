"""PlayerId enum for identifying players."""

from enum import Enum, unique
from typing import List


@unique
class PlayerId(Enum):
    """
    Identifies the two players in a tCHu game.
    """

    PLAYER_1 = 1
    PLAYER_2 = 2

    def next(self) -> 'PlayerId':
        """Return the other player."""
        if self == PlayerId.PLAYER_1:
            return PlayerId.PLAYER_2
        return PlayerId.PLAYER_1

    def __lt__(self, other: 'PlayerId') -> bool:
        """Compare players by their value."""
        if not isinstance(other, PlayerId):
            return NotImplemented
        return self.value < other.value


# List of all players in order
ALL: List[PlayerId] = list(PlayerId)

# Number of players
COUNT: int = len(ALL)
