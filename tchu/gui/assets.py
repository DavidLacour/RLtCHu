"""Asset loading for the Pygame GUI."""

from __future__ import annotations
import os
from pathlib import Path
from typing import Optional, Dict

import pygame


class Assets:
    """
    Manages game assets (images, fonts).

    This class handles loading and caching of game resources.
    """

    _instance: Optional[Assets] = None
    _initialized: bool = False

    def __init__(self):
        """Initialize the asset manager."""
        self._images: Dict[str, pygame.Surface] = {}
        self._fonts: Dict[str, pygame.font.Font] = {}
        self._resources_path: Path = Path(__file__).parent.parent.parent / "resources"

    @classmethod
    def get(cls) -> Assets:
        """Get the singleton asset manager instance."""
        if cls._instance is None:
            cls._instance = Assets()
        return cls._instance

    def init(self) -> None:
        """Initialize pygame and load assets. Call after pygame.init()."""
        if self._initialized:
            return

        self._load_images()
        self._load_fonts()
        self._initialized = True

    def _load_images(self) -> None:
        """Load all image assets."""
        image_files = {
            "map": "map.png",
            "locomotive": "locomotive.png",
            "train_car": "train-car.png",
        }

        for name, filename in image_files.items():
            path = self._resources_path / filename
            if path.exists():
                try:
                    # Load image - try convert_alpha first, fall back to plain load for headless mode
                    img = pygame.image.load(str(path))
                    try:
                        self._images[name] = img.convert_alpha()
                    except pygame.error:
                        # Headless mode - convert_alpha fails without display
                        self._images[name] = img
                except pygame.error as e:
                    print(f"Warning: Could not load {filename}: {e}")

    def _load_fonts(self) -> None:
        """Load fonts."""
        # Use system fonts
        self._fonts["default"] = pygame.font.SysFont("Arial", 16)
        self._fonts["title"] = pygame.font.SysFont("Arial", 24, bold=True)
        self._fonts["small"] = pygame.font.SysFont("Arial", 12)
        self._fonts["large"] = pygame.font.SysFont("Arial", 32, bold=True)

    def get_image(self, name: str) -> Optional[pygame.Surface]:
        """Get a loaded image by name."""
        return self._images.get(name)

    def get_font(self, name: str = "default") -> pygame.font.Font:
        """Get a loaded font by name."""
        return self._fonts.get(name, self._fonts["default"])

    @property
    def map_image(self) -> Optional[pygame.Surface]:
        """Get the map image."""
        return self._images.get("map")

    @property
    def locomotive_image(self) -> Optional[pygame.Surface]:
        """Get the locomotive image."""
        return self._images.get("locomotive")

    @property
    def train_car_image(self) -> Optional[pygame.Surface]:
        """Get the train car image."""
        return self._images.get("train_car")


def create_card_surface(
    color: tuple,
    width: int = 60,
    height: int = 90,
    is_locomotive: bool = False,
) -> pygame.Surface:
    """
    Create a card surface with the given color and train image overlay.

    Args:
        color: RGB color tuple for the card fill
        width: Card width in pixels
        height: Card height in pixels
        is_locomotive: If True, use locomotive image instead of train car

    Returns:
        A pygame Surface representing the card
    """
    surface = pygame.Surface((width, height), pygame.SRCALPHA)

    # Draw white card background with rounded corners
    pygame.draw.rect(surface, (255, 255, 255), (0, 0, width, height), border_radius=8)

    # Draw colored inner rectangle
    inner_margin = 4
    pygame.draw.rect(
        surface, color,
        (inner_margin, inner_margin, width - 2 * inner_margin, height - 2 * inner_margin),
        border_radius=6
    )

    # Add train image overlay if available
    assets = Assets.get()
    train_img = assets.locomotive_image if is_locomotive else assets.train_car_image

    if train_img:
        # Scale and center the train image
        img_width = width - 16
        img_height = int(train_img.get_height() * img_width / train_img.get_width())
        scaled_img = pygame.transform.scale(train_img, (img_width, img_height))

        # Make it semi-transparent
        scaled_img.set_alpha(80 if not is_locomotive else 180)

        # Center it on the card
        img_x = (width - img_width) // 2
        img_y = (height - img_height) // 2
        surface.blit(scaled_img, (img_x, img_y))

    # Draw border
    pygame.draw.rect(surface, (105, 105, 105), (0, 0, width, height), 2, border_radius=8)

    return surface


def create_button_surface(
    text: str,
    font: pygame.font.Font,
    width: int,
    height: int,
    bg_color: tuple,
    text_color: tuple = (255, 255, 255),
) -> pygame.Surface:
    """
    Create a button surface with text.

    Args:
        text: Button label
        font: Font for the text
        width: Button width
        height: Button height
        bg_color: Background color
        text_color: Text color

    Returns:
        A pygame Surface representing the button
    """
    surface = pygame.Surface((width, height), pygame.SRCALPHA)

    # Draw button background
    pygame.draw.rect(surface, bg_color, (0, 0, width, height), border_radius=4)
    pygame.draw.rect(surface, (100, 100, 100), (0, 0, width, height), 1, border_radius=4)

    # Draw text centered
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect(center=(width // 2, height // 2))
    surface.blit(text_surface, text_rect)

    return surface
