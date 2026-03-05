"""Color definitions for the Pygame GUI."""

from typing import Tuple

# Type alias for RGB color
RGB = Tuple[int, int, int]


class Colors:
    """Color constants used throughout the GUI."""

    # Background colors - lighter theme like Java version
    BACKGROUND = (240, 240, 240)  # Light gray background
    PANEL_BG = (255, 255, 255)    # White panels
    PANEL_HEADER = (245, 245, 245)  # Slightly darker header
    HIGHLIGHT = (230, 230, 230)
    SHADOW = (200, 200, 200)

    # Text colors
    TEXT_LIGHT = (255, 255, 255)
    TEXT_DARK = (50, 50, 50)      # Dark text for light backgrounds
    TEXT_MUTED = (120, 120, 120)
    TEXT_PRIMARY = (30, 30, 30)   # Primary dark text

    # Card colors (from Java CSS colors.css)
    BLACK = (127, 127, 127)    # #7f7f7f
    VIOLET = (235, 147, 219)   # #eb93db
    BLUE = (134, 170, 255)     # #86aaff
    GREEN = (146, 219, 152)    # #92db98
    YELLOW = (234, 232, 83)    # #eae853
    ORANGE = (225, 168, 79)    # #e1a84f
    RED = (233, 120, 125)      # #e9787d
    WHITE = (245, 245, 245)    # #f5f5f5
    NEUTRAL = (211, 211, 211)  # #d3d3d3
    LOCOMOTIVE = (72, 209, 204)  # mediumturquoise

    # Route level colors
    OVERGROUND = (139, 90, 43)  # Brown for surface
    UNDERGROUND = (80, 80, 80)  # Dark gray for tunnel

    # Player colors (from Java CSS) - more saturated
    PLAYER_1 = (100, 149, 237)   # Cornflower blue
    PLAYER_1_LIGHT = (173, 216, 230)  # Light blue background
    PLAYER_2 = (255, 105, 180)   # Hot pink
    PLAYER_2_LIGHT = (255, 182, 193)  # Light pink background

    # UI element colors
    BUTTON_NORMAL = (70, 130, 180)   # Steel blue
    BUTTON_HOVER = (100, 149, 237)   # Cornflower blue
    BUTTON_ACTIVE = (65, 105, 225)   # Royal blue
    BUTTON_TEXT = (255, 255, 255)
    BORDER = (180, 180, 180)
    BORDER_DARK = (100, 100, 100)
    SELECTED = (255, 215, 0)  # Gold for selection

    # Info panel colors
    INFO_POSITIVE = (46, 139, 87)    # Sea green for positive info
    INFO_NEGATIVE = (178, 34, 34)    # Firebrick for negative info

    # Card color mapping
    CARD_COLORS = {
        "BLACK": (127, 127, 127),
        "VIOLET": (235, 147, 219),
        "BLUE": (134, 170, 255),
        "GREEN": (146, 219, 152),
        "YELLOW": (234, 232, 83),
        "ORANGE": (225, 168, 79),
        "RED": (233, 120, 125),
        "WHITE": (245, 245, 245),
        "LOCOMOTIVE": (72, 209, 204),
        None: (211, 211, 211),  # Neutral for colorless routes
    }

    @classmethod
    def for_card(cls, card_name: str) -> RGB:
        """Get the color for a card type."""
        return cls.CARD_COLORS.get(card_name, cls.LOCOMOTIVE)

    @classmethod
    def for_route_color(cls, color_name: str | None) -> RGB:
        """Get the color for a route."""
        if color_name is None:
            return (100, 100, 100)  # Neutral
        return cls.CARD_COLORS.get(color_name, (100, 100, 100))

    @classmethod
    def for_player(cls, player_id_value: int) -> RGB:
        """Get the color for a player."""
        return cls.PLAYER_1 if player_id_value == 1 else cls.PLAYER_2

    @classmethod
    def for_player_light(cls, player_id_value: int) -> RGB:
        """Get the light background color for a player."""
        return cls.PLAYER_1_LIGHT if player_id_value == 1 else cls.PLAYER_2_LIGHT
