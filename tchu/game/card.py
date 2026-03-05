"""Card enum for wagon and locomotive cards."""

from enum import Enum, unique
from typing import List, Optional
from .color import Color


@unique
class Card(Enum):
    """
    The 9 types of cards in tCHu: 8 wagon cards (one per color) and 1 locomotive.

    Wagon cards are used to claim routes of matching color.
    Locomotive cards are wild and can be used for any route.
    """

    BLACK = "BLACK"
    VIOLET = "VIOLET"
    BLUE = "BLUE"
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    ORANGE = "ORANGE"
    RED = "RED"
    WHITE = "WHITE"
    LOCOMOTIVE = "LOCOMOTIVE"

    @classmethod
    def of(cls, color: Color) -> 'Card':
        """
        Return the wagon card corresponding to the given color.

        Args:
            color: The color of the wagon card

        Returns:
            The matching wagon Card
        """
        return cls[color.name]

    @property
    def color(self) -> Optional[Color]:
        """
        Return the color of this card, or None for locomotive.

        Returns:
            The Color for wagon cards, None for LOCOMOTIVE
        """
        if self == Card.LOCOMOTIVE:
            return None
        return Color[self.name]

    def __lt__(self, other: 'Card') -> bool:
        """Allow sorting of cards by their order in the enum."""
        if not isinstance(other, Card):
            return NotImplemented
        return list(Card).index(self) < list(Card).index(other)


# List of all cards in order
ALL: List[Card] = list(Card)

# List of wagon cards only (no locomotive)
CARS: List[Card] = [c for c in Card if c != Card.LOCOMOTIVE]

# Number of card types
COUNT: int = len(ALL)

# Add as class attributes for Java-style access (Card.CARS, Card.ALL, Card.COUNT)
Card.ALL = ALL
Card.CARS = CARS
Card.COUNT = COUNT
