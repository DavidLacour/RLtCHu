"""Cards view component for displaying face-up cards and player's hand."""

from __future__ import annotations
from typing import Optional, List, Callable
import pygame

from .colors import Colors
from .assets import Assets, create_card_surface
from ..game.card import Card, ALL as ALL_CARDS
from ..game.sorted_bag import SortedBag
from ..game import constants


class FaceUpCardsView:
    """
    Displays the ticket button, face-up cards and deck.

    Shows ticket gauge at top, 5 face-up cards vertically (like Java version),
    and the draw deck at bottom.
    """

    CARD_WIDTH = 55
    CARD_HEIGHT = 75
    CARD_SPACING = 8
    TICKET_BUTTON_HEIGHT = 30

    def __init__(self, x: int = 0, y: int = 0):
        """Initialize the face-up cards view."""
        self.x = x
        self.y = y
        self._assets = Assets.get()
        self._face_up_cards: List[Card] = []
        self._on_card_click: Optional[Callable[[int], None]] = None
        self._on_tickets_click: Optional[Callable[[], None]] = None
        self._can_draw: bool = True
        self._can_draw_tickets: bool = True
        self._card_surfaces: dict[Card, pygame.Surface] = {}
        self._deck_size: int = 0
        self._discard_size: int = 0
        self._tickets_count: int = 0
        self._total_tickets: int = 46  # Default Swiss map has 46 tickets

    def init_card_surfaces(self) -> None:
        """Pre-render card surfaces with smaller size for vertical layout."""
        for card in ALL_CARDS:
            color = Colors.for_card(card.name)
            is_loco = card == Card.LOCOMOTIVE
            self._card_surfaces[card] = create_card_surface(
                color, width=self.CARD_WIDTH, height=self.CARD_HEIGHT, is_locomotive=is_loco
            )

    def set_face_up_cards(self, cards: List[Card]) -> None:
        """Update the face-up cards."""
        self._face_up_cards = list(cards)

    def set_deck_and_discard_size(self, deck_size: int, discard_size: int) -> None:
        """Update the deck and discard pile sizes."""
        self._deck_size = deck_size
        self._discard_size = discard_size

    def set_can_draw(self, can_draw: bool) -> None:
        """Set whether cards can be drawn."""
        self._can_draw = can_draw

    def set_can_draw_tickets(self, can_draw: bool) -> None:
        """Set whether tickets can be drawn."""
        self._can_draw_tickets = can_draw

    def set_tickets_count(self, count: int, total: int = 46) -> None:
        """Update the tickets count and total."""
        self._tickets_count = count
        self._total_tickets = total

    def set_on_card_click(self, callback: Callable[[int], None]) -> None:
        """Set callback for when a card is clicked (slot index or -1 for deck)."""
        self._on_card_click = callback

    def set_on_tickets_click(self, callback: Callable[[], None]) -> None:
        """Set callback for when the tickets button is clicked."""
        self._on_tickets_click = callback

    @property
    def width(self) -> int:
        """Get the view width."""
        return self.CARD_WIDTH + 20

    @property
    def height(self) -> int:
        """Get the view height (includes ticket bar at top)."""
        # Ticket bar + 5 face-up cards + deck + padding
        return self.TICKET_BUTTON_HEIGHT + self.CARD_SPACING + (self.CARD_HEIGHT + self.CARD_SPACING) * 6 + 40

    def render(self, surface: pygame.Surface) -> None:
        """Render the ticket bar and face-up cards vertically onto the given surface."""
        card_x = self.x

        # Draw ticket button at top
        self._draw_tickets_button(surface, card_x, self.y)

        # Calculate offset for cards (below ticket bar)
        cards_start_y = self.y + self.TICKET_BUTTON_HEIGHT + self.CARD_SPACING

        # Draw face-up cards vertically (slots 0-4)
        for i, card in enumerate(self._face_up_cards[:5]):
            card_y = cards_start_y + i * (self.CARD_HEIGHT + self.CARD_SPACING)
            self._draw_card(surface, card, card_x, card_y)
            # Grey overlay if can't draw
            if not self._can_draw:
                overlay = pygame.Surface((self.CARD_WIDTH, self.CARD_HEIGHT), pygame.SRCALPHA)
                overlay.fill((128, 128, 128, 160))
                surface.blit(overlay, (card_x, card_y))

        # Draw deck (slot -1) at bottom
        deck_y = cards_start_y + 5 * (self.CARD_HEIGHT + self.CARD_SPACING) + 10
        self._draw_deck(surface, card_x, deck_y)
        # Grey overlay on deck if can't draw
        if not self._can_draw:
            overlay = pygame.Surface((self.CARD_WIDTH, self.CARD_HEIGHT), pygame.SRCALPHA)
            overlay.fill((128, 128, 128, 160))
            surface.blit(overlay, (card_x, deck_y))

    def _draw_tickets_button(self, surface: pygame.Surface, x: int, y: int) -> None:
        """Draw the tickets button with progress gauge."""
        width = self.CARD_WIDTH
        height = self.TICKET_BUTTON_HEIGHT

        # Background
        bg_color = (220, 200, 160) if self._can_draw_tickets else (180, 180, 180)
        pygame.draw.rect(surface, Colors.SHADOW, (x + 2, y + 2, width, height), border_radius=4)
        pygame.draw.rect(surface, bg_color, (x, y, width, height), border_radius=4)
        pygame.draw.rect(surface, Colors.BORDER_DARK, (x, y, width, height), 1, border_radius=4)

        # Calculate ticket percentage
        ticket_percent = self._tickets_count / self._total_tickets if self._total_tickets > 0 else 0

        # Progress bar (horizontal)
        bar_margin = 4
        bar_width = width - 2 * bar_margin
        bar_height = 6
        bar_x = x + bar_margin
        bar_y = y + height - bar_margin - bar_height

        # Bar background
        pygame.draw.rect(surface, (100, 80, 60), (bar_x, bar_y, bar_width, bar_height), border_radius=2)

        # Bar fill
        fill_width = int(bar_width * ticket_percent)
        if fill_width > 0:
            if ticket_percent > 0.5:
                fill_color = (80, 180, 80)  # Green
            elif ticket_percent > 0.2:
                fill_color = (200, 180, 60)  # Yellow
            else:
                fill_color = (200, 80, 80)  # Red
            pygame.draw.rect(surface, fill_color, (bar_x, bar_y, fill_width, bar_height), border_radius=2)

        # "TICKETS" label
        font = self._assets.get_font("small")
        text = font.render("TICKETS", True, Colors.TEXT_DARK)
        text_rect = text.get_rect(center=(x + width // 2, y + (height - bar_height) // 2))
        surface.blit(text, text_rect)

    def _draw_card(self, surface: pygame.Surface, card: Card, x: int, y: int) -> None:
        """Draw a single card."""
        if card in self._card_surfaces:
            surface.blit(self._card_surfaces[card], (x, y))
        else:
            # Fallback: draw colored rectangle with nice styling
            color = Colors.for_card(card.name)
            # Shadow
            pygame.draw.rect(surface, Colors.SHADOW, (x + 2, y + 2, self.CARD_WIDTH, self.CARD_HEIGHT), border_radius=6)
            # Card background
            pygame.draw.rect(surface, (255, 255, 255), (x, y, self.CARD_WIDTH, self.CARD_HEIGHT), border_radius=6)
            # Colored inner
            pygame.draw.rect(surface, color, (x + 3, y + 3, self.CARD_WIDTH - 6, self.CARD_HEIGHT - 6), border_radius=4)
            # Border
            pygame.draw.rect(surface, Colors.BORDER, (x, y, self.CARD_WIDTH, self.CARD_HEIGHT), 1, border_radius=6)

    def _draw_deck(self, surface: pygame.Surface, x: int, y: int) -> None:
        """Draw the deck with progress bar showing remaining cards."""
        # Draw deck as a stack with shadow effect
        for i in range(3):
            offset = 2 - i
            pygame.draw.rect(
                surface, Colors.SHADOW,
                (x + offset, y + offset, self.CARD_WIDTH, self.CARD_HEIGHT),
                border_radius=6
            )

        # Main deck card
        pygame.draw.rect(surface, (245, 245, 245), (x, y, self.CARD_WIDTH, self.CARD_HEIGHT), border_radius=6)
        pygame.draw.rect(surface, (100, 80, 60), (x + 3, y + 3, self.CARD_WIDTH - 6, self.CARD_HEIGHT - 6), border_radius=4)
        pygame.draw.rect(surface, Colors.BORDER_DARK, (x, y, self.CARD_WIDTH, self.CARD_HEIGHT), 2, border_radius=6)

        # Calculate deck percentage (fraction of ALL cards still in deck+discards)
        # This matches the Java implementation: (deckSize + discardsSize) / TOTAL_CARDS_COUNT
        deck_and_discards = self._deck_size + self._discard_size
        deck_percent = deck_and_discards / constants.TOTAL_CARDS_COUNT

        # Draw progress bar (vertical, filling from bottom)
        bar_margin = 6
        bar_width = self.CARD_WIDTH - 2 * bar_margin
        bar_height = self.CARD_HEIGHT - 2 * bar_margin - 15  # Leave space for label
        bar_x = x + bar_margin
        bar_y = y + bar_margin

        # Bar background (empty)
        pygame.draw.rect(surface, (60, 50, 40), (bar_x, bar_y, bar_width, bar_height), border_radius=3)

        # Bar fill (from bottom up)
        fill_height = int(bar_height * deck_percent)
        if fill_height > 0:
            fill_y = bar_y + bar_height - fill_height
            # Color gradient based on percentage
            if deck_percent > 0.5:
                fill_color = (80, 180, 80)  # Green
            elif deck_percent > 0.2:
                fill_color = (200, 180, 60)  # Yellow
            else:
                fill_color = (200, 80, 80)  # Red
            pygame.draw.rect(surface, fill_color, (bar_x, fill_y, bar_width, fill_height), border_radius=3)

        # Draw "DECK" label at bottom
        font = self._assets.get_font("small")
        text = font.render("DECK", True, Colors.TEXT_LIGHT)
        text_rect = text.get_rect(center=(x + self.CARD_WIDTH // 2, y + self.CARD_HEIGHT - 10))
        surface.blit(text, text_rect)

    def handle_click(self, screen_x: int, screen_y: int) -> Optional[int]:
        """
        Handle a mouse click.

        Returns the slot index (0-4) or -1 for deck, -2 for tickets, None if not clicked.
        """
        card_x = self.x

        # Check ticket button at top
        if (self._can_draw_tickets and
            card_x <= screen_x < card_x + self.CARD_WIDTH and
            self.y <= screen_y < self.y + self.TICKET_BUTTON_HEIGHT):
            if self._on_tickets_click:
                self._on_tickets_click()
            return constants.TICKETS_SLOT

        if not self._can_draw:
            return None

        # Calculate offset for cards (below ticket bar)
        cards_start_y = self.y + self.TICKET_BUTTON_HEIGHT + self.CARD_SPACING

        # Check face-up cards (vertical layout)
        for i in range(min(5, len(self._face_up_cards))):
            card_y = cards_start_y + i * (self.CARD_HEIGHT + self.CARD_SPACING)
            if (card_x <= screen_x < card_x + self.CARD_WIDTH and
                card_y <= screen_y < card_y + self.CARD_HEIGHT):
                if self._on_card_click:
                    self._on_card_click(i)
                return i

        # Check deck
        deck_y = cards_start_y + 5 * (self.CARD_HEIGHT + self.CARD_SPACING) + 10
        if (card_x <= screen_x < card_x + self.CARD_WIDTH and
            deck_y <= screen_y < deck_y + self.CARD_HEIGHT):
            if self._on_card_click:
                self._on_card_click(constants.DECK_SLOT)
            return constants.DECK_SLOT

        return None


class HandView:
    """
    Displays the player's hand of cards.

    Shows cards grouped by type with counts, styled like Java version.
    """

    CARD_WIDTH = 65
    CARD_HEIGHT = 85
    CARD_SPACING = 8

    def __init__(self, x: int = 0, y: int = 0):
        """Initialize the hand view."""
        self.x = x
        self.y = y
        self._assets = Assets.get()
        self._cards: SortedBag[Card] = SortedBag()
        self._selected_cards: SortedBag[Card] = SortedBag()
        self._on_card_select: Optional[Callable[[Card], None]] = None
        self._card_surfaces: dict[Card, pygame.Surface] = {}
        self._empty_card_surfaces: dict[Card, pygame.Surface] = {}

    def init_card_surfaces(self) -> None:
        """Pre-render card surfaces."""
        for card in ALL_CARDS:
            color = Colors.for_card(card.name)
            is_loco = card == Card.LOCOMOTIVE
            # Normal card surface
            self._card_surfaces[card] = create_card_surface(
                color, width=self.CARD_WIDTH, height=self.CARD_HEIGHT, is_locomotive=is_loco
            )
            # Dimmed surface for empty cards
            dim_color = tuple(c // 2 + 100 for c in color)
            self._empty_card_surfaces[card] = create_card_surface(
                dim_color, width=self.CARD_WIDTH, height=self.CARD_HEIGHT, is_locomotive=is_loco
            )

    def set_cards(self, cards: SortedBag[Card]) -> None:
        """Update the player's hand."""
        self._cards = cards

    def set_selected_cards(self, cards: SortedBag[Card]) -> None:
        """Set the currently selected cards."""
        self._selected_cards = cards

    def set_on_card_select(self, callback: Callable[[Card], None]) -> None:
        """Set callback for when a card is selected."""
        self._on_card_select = callback

    @property
    def width(self) -> int:
        """Get the view width."""
        return (self.CARD_WIDTH + self.CARD_SPACING) * 9 + self.CARD_SPACING

    @property
    def height(self) -> int:
        """Get the view height."""
        return self.CARD_HEIGHT + 35

    def render(self, surface: pygame.Surface) -> None:
        """Render the hand onto the given surface."""
        font = self._assets.get_font("default")
        small_font = self._assets.get_font("small")

        # Draw background panel for hand
        panel_width = self.width + 20
        panel_height = self.height + 10
        pygame.draw.rect(surface, Colors.PANEL_BG,
                        (self.x - 10, self.y - 5, panel_width, panel_height), border_radius=8)
        pygame.draw.rect(surface, Colors.BORDER,
                        (self.x - 10, self.y - 5, panel_width, panel_height), 1, border_radius=8)

        card_y = self.y + 5

        # Draw each card type
        for i, card in enumerate(ALL_CARDS):
            count = self._cards.count_of(card)
            selected_count = self._selected_cards.count_of(card)

            card_x = self.x + i * (self.CARD_WIDTH + self.CARD_SPACING)
            has_cards = count > 0

            # Shadow for cards with count
            if has_cards:
                pygame.draw.rect(surface, Colors.SHADOW,
                               (card_x + 2, card_y + 2, self.CARD_WIDTH, self.CARD_HEIGHT), border_radius=6)

            # Draw card using pre-rendered surface
            if card in self._card_surfaces and has_cards:
                surface.blit(self._card_surfaces[card], (card_x, card_y))
            elif card in self._empty_card_surfaces:
                surface.blit(self._empty_card_surfaces[card], (card_x, card_y))
            else:
                # Fallback if surfaces not initialized
                color = Colors.for_card(card.name)
                pygame.draw.rect(surface, (200, 200, 200) if not has_cards else (255, 255, 255),
                               (card_x, card_y, self.CARD_WIDTH, self.CARD_HEIGHT), border_radius=6)
                pygame.draw.rect(surface, color,
                               (card_x + 4, card_y + 4, self.CARD_WIDTH - 8, self.CARD_HEIGHT - 8), border_radius=4)
                pygame.draw.rect(surface, Colors.BORDER,
                               (card_x, card_y, self.CARD_WIDTH, self.CARD_HEIGHT), 1, border_radius=6)

            # Highlight if selected
            if selected_count > 0:
                pygame.draw.rect(surface, Colors.SELECTED,
                               (card_x - 2, card_y - 2, self.CARD_WIDTH + 4, self.CARD_HEIGHT + 4), 3, border_radius=8)

            # Draw count badge
            if count > 0:
                badge_x = card_x + self.CARD_WIDTH - 18
                badge_y = card_y + self.CARD_HEIGHT - 18
                pygame.draw.circle(surface, (50, 50, 50), (badge_x, badge_y), 12)
                pygame.draw.circle(surface, Colors.TEXT_LIGHT, (badge_x, badge_y), 12, 1)
                count_text = small_font.render(str(count), True, Colors.TEXT_LIGHT)
                count_rect = count_text.get_rect(center=(badge_x, badge_y))
                surface.blit(count_text, count_rect)

    def handle_click(self, screen_x: int, screen_y: int) -> Optional[Card]:
        """Handle a click on the hand."""
        card_y = self.y + 5

        for i, card in enumerate(ALL_CARDS):
            card_x = self.x + i * (self.CARD_WIDTH + self.CARD_SPACING)

            if (card_x <= screen_x < card_x + self.CARD_WIDTH and
                card_y <= screen_y < card_y + self.CARD_HEIGHT):
                if self._cards.count_of(card) > 0:
                    if self._on_card_select:
                        self._on_card_select(card)
                    return card

        return None
