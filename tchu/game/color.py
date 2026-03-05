"""Color enum for wagon cards and routes."""

from enum import Enum, unique
from typing import List


@unique
class Color(Enum):
    """
    The 8 colors used for wagon cards and routes in tCHu.

    Note: Routes and cards can also be 'neutral' (no color),
    represented by None rather than a Color value.
    """

    BLACK = "BLACK"
    VIOLET = "VIOLET"
    BLUE = "BLUE"
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    ORANGE = "ORANGE"
    RED = "RED"
    WHITE = "WHITE"

    def __lt__(self, other: 'Color') -> bool:
        """Allow sorting of colors by their order in the enum."""
        if not isinstance(other, Color):
            return NotImplemented
        return list(Color).index(self) < list(Color).index(other)


# List of all colors in order
ALL: List[Color] = list(Color)

# Number of colors
COUNT: int = len(ALL)
