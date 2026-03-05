"""Game constants for tCHu."""

from typing import List


# === Card Counts ===

# Number of wagon cards of each color
CAR_CARDS_COUNT: int = 12

# Number of locomotive cards
LOCOMOTIVE_CARDS_COUNT: int = 14

# Total number of cards (14 locomotives + 12*8 wagons = 110)
TOTAL_CARDS_COUNT: int = LOCOMOTIVE_CARDS_COUNT + CAR_CARDS_COUNT * 8


# === Face-up Cards ===

# Special slot number indicating the deck (for drawing blind)
DECK_SLOT: int = -1

# Special slot number indicating the tickets button
TICKETS_SLOT: int = -2

# List of face-up card slot indices
FACE_UP_CARD_SLOTS: List[int] = [0, 1, 2, 3, 4]

# Number of face-up card slots
FACE_UP_CARDS_COUNT: int = len(FACE_UP_CARD_SLOTS)


# === Initial Distribution ===

# Number of tickets distributed to each player at game start
INITIAL_TICKETS_COUNT: int = 5

# Number of cards distributed to each player at game start
INITIAL_CARDS_COUNT: int = 4

# Number of wagons (train cars) each player starts with
INITIAL_CAR_COUNT: int = 40


# === In-Game Drawing ===

# Number of tickets drawn at once during the game
IN_GAME_TICKETS_COUNT: int = 3

# Maximum number of tickets a player can discard when drawing
DISCARDABLE_TICKETS_COUNT: int = 2

# Number of additional cards drawn when claiming a tunnel
ADDITIONAL_TUNNEL_CARDS: int = 3


# === Route Points ===

# Points awarded for claiming routes of length 1-6
# Index 0 is invalid (no routes of length 0)
ROUTE_CLAIM_POINTS: List[int] = [
    -999999,  # Length 0 (invalid)
    1,        # Length 1
    2,        # Length 2
    4,        # Length 3
    7,        # Length 4
    10,       # Length 5
    15,       # Length 6
]

# Minimum route length
MIN_ROUTE_LENGTH: int = 1

# Maximum route length
MAX_ROUTE_LENGTH: int = len(ROUTE_CLAIM_POINTS) - 1


# === Bonus Points ===

# Points awarded to player(s) with the longest trail
LONGEST_TRAIL_BONUS_POINTS: int = 10


# === All Cards (computed lazily) ===

def _compute_all_cards():
    """Compute the complete deck of all cards."""
    from .sorted_bag import SortedBagBuilder
    from .card import Card, CARS

    builder = SortedBagBuilder()
    builder.add(Card.LOCOMOTIVE, LOCOMOTIVE_CARDS_COUNT)
    for car in CARS:
        builder.add(car, CAR_CARDS_COUNT)
    return builder.build()


# Lazily computed on first access
_ALL_CARDS = None


@property
def ALL_CARDS():
    """All 110 cards in the game."""
    global _ALL_CARDS
    if _ALL_CARDS is None:
        _ALL_CARDS = _compute_all_cards()
    return _ALL_CARDS


# For direct access, compute immediately
ALL_CARDS = _compute_all_cards()
