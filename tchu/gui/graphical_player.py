"""GraphicalPlayer - Pygame-based GUI player implementation."""

from __future__ import annotations
from typing import Dict, List, Optional
import threading
import queue
import pygame

from .colors import Colors
from .strings import Strings
from .info import Info
from .assets import Assets
from .map_view import MapView
from .cards_view import FaceUpCardsView, HandView
from ..game.player import Player, TurnKind
from ..game.player_id import PlayerId
from ..game.public_game_state import PublicGameState
from ..game.player_state import PlayerState
from ..game.ticket import Ticket
from ..game.card import Card
from ..game.route import Route
from ..game.sorted_bag import SortedBag
from ..game import constants


class GraphicalPlayer(Player):
    """
    Pygame-based graphical player implementation.

    This player renders the game state and allows user interaction
    through the Pygame GUI.
    """

    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 820

    # Layout constants - like Java version with panels on left
    LEFT_PANEL_WIDTH = 220
    RIGHT_PANEL_WIDTH = 120
    MAP_X = 230
    MAP_Y = 10

    # Class-level shared screen for two-player mode
    _shared_screen: Optional[pygame.Surface] = None
    _shared_initialized: bool = False

    def __init__(self, shared_mode: bool = False):
        """Initialize the graphical player.

        Args:
            shared_mode: If True, share the window with other players (for two-player local mode)
        """
        self._own_id: Optional[PlayerId] = None
        self._player_names: Dict[PlayerId, str] = {}
        self._player_infos: Dict[PlayerId, Info] = {}  # Info generators for each player
        self._game_state: Optional[PublicGameState] = None
        self._own_state: Optional[PlayerState] = None
        self._initial_tickets: Optional[SortedBag[Ticket]] = None
        self._tickets: List[Ticket] = []  # Player's current tickets
        self._messages: List[str] = []

        # Pygame components
        self._screen: Optional[pygame.Surface] = None
        self._clock: Optional[pygame.time.Clock] = None
        self._assets: Optional[Assets] = None
        self._map_view: Optional[MapView] = None
        self._face_up_cards_view: Optional[FaceUpCardsView] = None
        self._hand_view: Optional[HandView] = None

        # User input handling
        self._input_queue: queue.Queue = queue.Queue()
        self._waiting_for: Optional[str] = None
        self._selected_cards: SortedBag[Card] = SortedBag()
        self._selected_route: Optional[Route] = None
        self._pending_slot: Optional[int] = None  # For click-to-draw cards

        # GUI state
        self._running = False
        self._initialized = False
        self._shared_mode = shared_mode
        self._game_over = False
        self._game_over_text: List[str] = []
        self._show_tickets_overlay = False

        # Button states (kept for compatibility but not rendered)
        self._buttons: Dict[str, pygame.Rect] = {}
        self._hovered_button: Optional[str] = None

    def _init_pygame(self) -> None:
        """Initialize Pygame and create the window."""
        if self._initialized:
            return

        # In shared mode, reuse existing pygame window
        if self._shared_mode and GraphicalPlayer._shared_initialized:
            self._screen = GraphicalPlayer._shared_screen
        else:
            pygame.init()
            pygame.font.init()
            self._screen = pygame.display.set_mode((self.WINDOW_WIDTH, self.WINDOW_HEIGHT))

            if self._shared_mode:
                GraphicalPlayer._shared_screen = self._screen
                GraphicalPlayer._shared_initialized = True

        self._update_window_title()

        self._clock = pygame.time.Clock()
        self._assets = Assets.get()
        self._assets.init()

        # Calculate map dimensions
        map_width = self.WINDOW_WIDTH - self.LEFT_PANEL_WIDTH - self.RIGHT_PANEL_WIDTH - 40
        map_scale = map_width / 1120  # Original map.png is 1120x730

        # Create views - map in center, face-up cards on right
        self._map_view = MapView(x=self.MAP_X, y=self.MAP_Y, scale=map_scale)
        # Face-up cards go on the right side of the map
        cards_x = self.MAP_X + int(map_width) + 10
        self._face_up_cards_view = FaceUpCardsView(x=cards_x, y=10)
        self._face_up_cards_view.init_card_surfaces()
        self._hand_view = HandView(x=self.MAP_X, y=self.WINDOW_HEIGHT - 130)
        self._hand_view.init_card_surfaces()

        self._initialized = True
        self._running = True

    def _update_window_title(self) -> None:
        """Update the window title to show current player."""
        if self._own_id and self._player_names:
            name = self._player_names.get(self._own_id, f"Player {self._own_id.value}")
            pygame.display.set_caption(f"tCHu - {name}")
        else:
            pygame.display.set_caption("tCHu - Swiss Ticket to Ride")

    def _render(self) -> None:
        """Render the current game state."""
        if not self._screen:
            return

        self._screen.fill(Colors.BACKGROUND)

        # Render left panel with player info (like Java version)
        self._render_left_panel()

        # Render map
        if self._map_view:
            map_surface = self._map_view.render()
            self._screen.blit(map_surface, (self._map_view.x, self._map_view.y))

        # Render face-up cards (vertical on right side like Java)
        if self._face_up_cards_view and self._game_state:
            card_state = self._game_state.card_state
            self._face_up_cards_view.set_face_up_cards(list(card_state.face_up_cards))
            self._face_up_cards_view.set_deck_and_discard_size(card_state.deck_size, card_state.discards_size)
            # Update ticket count for the ticket gauge bar
            self._face_up_cards_view.set_tickets_count(self._game_state.tickets_count)
            self._face_up_cards_view.set_can_draw_tickets(
                self._waiting_for == "next_turn" and self._game_state.can_draw_tickets()
            )
            # Disable card drawing when deck+discards are too low
            self._face_up_cards_view.set_can_draw(self._game_state.can_draw_cards())
            self._face_up_cards_view.render(self._screen)

        # Render hand at bottom
        if self._hand_view and self._own_state:
            self._hand_view.set_cards(self._own_state.cards())
            self._hand_view.set_selected_cards(self._selected_cards)
            self._hand_view.render(self._screen)

        # Render action buttons
        self._render_action_buttons()

        # Render tickets display at bottom left + overflow on bottom right
        self._render_tickets()
        self._render_tickets_overflow()

        # Render waiting indicator
        if self._waiting_for:
            self._render_waiting_indicator()

        # Tickets overlay (view all tickets)
        if self._show_tickets_overlay:
            self._render_tickets_overlay()

        # Game over overlay
        if self._game_over and self._game_over_text:
            self._render_game_over_overlay()

        pygame.display.flip()

    def _render_left_panel(self) -> None:
        """Render the left panel with player info and messages (like Java version)."""
        if not self._assets or not self._screen:
            return

        panel_x = 5
        panel_width = self.LEFT_PANEL_WIDTH - 10
        font = self._assets.get_font("default")
        small_font = self._assets.get_font("small")

        y = 10

        # Render each player's info panel
        for pid in PlayerId:
            name = self._player_names.get(pid, f"Player {pid.value}")
            is_current = self._game_state and self._game_state.current_player_id == pid
            is_self = pid == self._own_id
            player_color = Colors.for_player(pid.value)
            player_light = Colors.for_player_light(pid.value)

            panel_height = 130

            # Panel background with player color header
            pygame.draw.rect(self._screen, Colors.PANEL_BG,
                           (panel_x, y, panel_width, panel_height), border_radius=8)

            # Colored header bar
            header_color = player_color if is_current else player_light
            pygame.draw.rect(self._screen, header_color,
                           (panel_x, y, panel_width, 28),
                           border_top_left_radius=8, border_top_right_radius=8)

            # Current player indicator
            if is_current:
                pygame.draw.rect(self._screen, (255, 215, 0),  # Gold border
                               (panel_x, y, panel_width, panel_height), 3, border_radius=8)

            # Player name with colored circle
            circle_x = panel_x + 15
            pygame.draw.circle(self._screen, player_color, (circle_x, y + 14), 8)
            if is_self:
                pygame.draw.circle(self._screen, (255, 255, 255), (circle_x, y + 14), 4)

            name_label = f"{name}" + (" (You)" if is_self else "")
            text_color = Colors.TEXT_LIGHT if is_current else Colors.TEXT_DARK
            name_text = font.render(name_label, True, text_color)
            self._screen.blit(name_text, (panel_x + 28, y + 6))

            # Player stats - format like Java: "– X billets," etc.
            stats_y = y + 35
            if self._game_state:
                ps = self._game_state.player_state(pid)
                car_count = ps.car_count() if callable(getattr(ps, 'car_count', None)) else 40 - sum(r.length for r in ps.routes)
                points = ps.claim_points()

                # Stats in Java format
                stats_lines = [
                    f"– {ps.ticket_count} ticket{Strings.plural(ps.ticket_count)},",
                    f"– {ps.card_count} card{Strings.plural(ps.card_count)},",
                    f"– {car_count} car{Strings.plural(car_count)},",
                    f"– {points} point{Strings.plural(points)}.",
                ]

                for i, line in enumerate(stats_lines):
                    stat_text = small_font.render(line, True, Colors.TEXT_DARK)
                    self._screen.blit(stat_text, (panel_x + 10, stats_y + i * 18))

            y += panel_height + 10

        # Messages panel — stop above the tickets panel (which starts at WINDOW_HEIGHT - 160)
        msg_panel_height = self.WINDOW_HEIGHT - y - 165
        pygame.draw.rect(self._screen, Colors.PANEL_BG,
                       (panel_x, y, panel_width, msg_panel_height), border_radius=8)

        # Messages header
        pygame.draw.rect(self._screen, Colors.PANEL_HEADER,
                       (panel_x, y, panel_width, 25),
                       border_top_left_radius=8, border_top_right_radius=8)
        title = font.render("Messages", True, Colors.TEXT_DARK)
        self._screen.blit(title, (panel_x + 10, y + 4))

        # Draw messages with text wrapping
        msg_y = y + 30
        max_y = y + msg_panel_height - 5
        max_text_width = panel_width - 16

        # Calculate how many messages we can show (estimate)
        available_lines = (msg_panel_height - 35) // 16
        messages_to_show = min(len(self._messages), available_lines)

        for msg in self._messages[-messages_to_show:]:
            if msg_y >= max_y:
                break

            # Wrap text if too wide
            if small_font.size(msg)[0] > max_text_width:
                words = msg.split(' ')
                lines = []
                current_line = ""
                for word in words:
                    test = current_line + (" " if current_line else "") + word
                    if small_font.size(test)[0] <= max_text_width:
                        current_line = test
                    else:
                        if current_line:
                            lines.append(current_line)
                        current_line = word
                if current_line:
                    lines.append(current_line)

                for line in lines:
                    if msg_y >= max_y:
                        break
                    text = small_font.render(line, True, Colors.TEXT_MUTED)
                    self._screen.blit(text, (panel_x + 8, msg_y))
                    msg_y += 16
            else:
                text = small_font.render(msg, True, Colors.TEXT_MUTED)
                self._screen.blit(text, (panel_x + 8, msg_y))
                msg_y += 16

    @staticmethod
    def _truncate_text(font, text: str, max_width: int) -> str:
        """Truncate text with '...' if it exceeds max_width pixels."""
        if font.size(text)[0] <= max_width:
            return text
        while len(text) > 1 and font.size(text + "...")[0] > max_width:
            text = text[:-1]
        return text + "..."

    def _get_ticket_color(self, ticket: Ticket) -> tuple:
        """Get display color for a ticket based on completion status."""
        try:
            if self._own_state and hasattr(self._own_state, 'connectivity'):
                connectivity = self._own_state.connectivity()
                if connectivity and hasattr(connectivity, 'connected'):
                    points = ticket.points(connectivity)
                    if points > 0:
                        return Colors.INFO_POSITIVE  # Green for completed
                    else:
                        return Colors.INFO_NEGATIVE  # Red for incomplete
        except Exception:
            pass
        return Colors.TEXT_DARK

    def _render_tickets(self) -> None:
        """Render the player's tickets at the bottom left (like Java version)."""
        if not self._assets or not self._screen:
            return

        font = self._assets.get_font("small")
        header_font = self._assets.get_font("default")
        panel_x = 5
        panel_width = self.LEFT_PANEL_WIDTH - 10
        panel_y = self.WINDOW_HEIGHT - 160
        panel_height = 150

        # Highlight if it's player's turn AND tickets can be drawn
        can_draw = self._game_state.can_draw_tickets() if self._game_state else False
        is_draw_clickable = self._waiting_for == "next_turn" and can_draw

        # Background panel
        bg_color = (240, 245, 250) if is_draw_clickable else Colors.PANEL_BG
        pygame.draw.rect(self._screen, bg_color,
                        (panel_x, panel_y, panel_width, panel_height), border_radius=8)

        # Border - highlight when clickable
        border_color = Colors.INFO_POSITIVE if is_draw_clickable else Colors.BORDER
        border_width = 2 if is_draw_clickable else 1
        pygame.draw.rect(self._screen, border_color,
                        (panel_x, panel_y, panel_width, panel_height), border_width, border_radius=8)

        # Header
        header_text = "Tickets (click to view)"
        header = header_font.render(header_text, True, Colors.TEXT_DARK)
        self._screen.blit(header, (panel_x + 8, panel_y + 5))

        # Render tickets with text wrapping
        y = panel_y + 26
        max_y = panel_y + panel_height - 20  # Reserve space for overflow indicator
        max_text_width = panel_width - 16

        self._tickets_rendered_count = 0
        for ticket in self._tickets:
            if y >= max_y:
                break

            text_str = ticket.text if isinstance(ticket.text, str) else str(ticket)
            color = self._get_ticket_color(ticket)

            # Wrap text if too wide
            if font.size(text_str)[0] > max_text_width:
                words = text_str.split(' ')
                line1 = ""
                line2 = ""
                for word in words:
                    test = line1 + (" " if line1 else "") + word
                    if font.size(test)[0] <= max_text_width:
                        line1 = test
                    else:
                        line2 += (" " if line2 else "") + word

                text1 = font.render(self._truncate_text(font, line1, max_text_width), True, color)
                self._screen.blit(text1, (panel_x + 8, y))
                y += 16
                if line2 and y < max_y:
                    line2_trunc = self._truncate_text(font, line2.strip(), max_text_width - 4)
                    text2 = font.render(line2_trunc, True, color)
                    self._screen.blit(text2, (panel_x + 12, y))
                    y += 16
            else:
                text = font.render(text_str, True, color)
                self._screen.blit(text, (panel_x + 8, y))
                y += 18
            self._tickets_rendered_count += 1

        # Overflow hint
        remaining = len(self._tickets) - self._tickets_rendered_count
        if remaining > 0:
            more_text = f"+{remaining} more  >>>"
            more_surf = font.render(more_text, True, (70, 130, 200))
            self._screen.blit(more_surf, (panel_x + 8, panel_y + panel_height - 16))

    def _render_tickets_overflow(self) -> None:
        """Render overflow tickets in a panel at bottom-right (between hand and face-up cards)."""
        if not self._assets or not self._screen:
            return
        rendered = getattr(self, '_tickets_rendered_count', len(self._tickets))
        overflow_tickets = self._tickets[rendered:]
        if not overflow_tickets:
            return

        font = self._assets.get_font("small")
        header_font = self._assets.get_font("default")

        # Position: after the hand cards, before the face-up cards column
        # HandView uses CARD_WIDTH=65, CARD_SPACING=8, 9 cards, panel has +20 padding
        hand_panel_w = (65 + 8) * 9 + 8 + 20
        hand_end_x = self.MAP_X - 10 + hand_panel_w + 5  # hand panel right edge + gap
        cards_col_x = self.WINDOW_WIDTH - self.RIGHT_PANEL_WIDTH - 10
        panel_width = max(200, cards_col_x - hand_end_x)
        panel_height = 150
        panel_x = hand_end_x
        panel_y = self.WINDOW_HEIGHT - 160

        # Background
        pygame.draw.rect(self._screen, Colors.PANEL_BG,
                        (panel_x, panel_y, panel_width, panel_height), border_radius=8)
        pygame.draw.rect(self._screen, Colors.BORDER,
                        (panel_x, panel_y, panel_width, panel_height), 1, border_radius=8)

        # Header
        header = header_font.render(f"More Tickets (+{len(overflow_tickets)})", True, Colors.TEXT_DARK)
        self._screen.blit(header, (panel_x + 8, panel_y + 5))

        # Render overflow tickets
        y = panel_y + 26
        max_y = panel_y + panel_height - 5
        max_text_width = panel_width - 16

        for ticket in overflow_tickets:
            if y >= max_y:
                remaining = len(overflow_tickets) - overflow_tickets.index(ticket)
                hint = font.render(f"+{remaining} more (click to view all)", True, (70, 130, 200))
                self._screen.blit(hint, (panel_x + 8, y))
                break

            text_str = ticket.text if isinstance(ticket.text, str) else str(ticket)
            color = self._get_ticket_color(ticket)
            display_str = self._truncate_text(font, text_str, max_text_width)
            text_surf = font.render(display_str, True, color)
            self._screen.blit(text_surf, (panel_x + 8, y))
            y += 18

        # Store rect for click detection
        self._tickets_overflow_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)

    def _render_tickets_overlay(self) -> None:
        """Render a full-screen overlay showing all tickets."""
        if not self._assets or not self._screen:
            return

        font = self._assets.get_font("small")
        header_font = self._assets.get_font("default")

        # Semi-transparent dark backdrop
        overlay = pygame.Surface((self.WINDOW_WIDTH, self.WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self._screen.blit(overlay, (0, 0))

        # Panel dimensions
        panel_w = 500
        line_height = 22
        header_h = 40
        padding = 16
        n_tickets = len(self._tickets)
        content_h = n_tickets * line_height + padding
        panel_h = min(header_h + content_h + padding, self.WINDOW_HEIGHT - 80)
        panel_x = (self.WINDOW_WIDTH - panel_w) // 2
        panel_y = (self.WINDOW_HEIGHT - panel_h) // 2

        # Panel background
        pygame.draw.rect(self._screen, (255, 255, 255),
                        (panel_x, panel_y, panel_w, panel_h), border_radius=12)
        pygame.draw.rect(self._screen, (80, 80, 100),
                        (panel_x, panel_y, panel_w, panel_h), 2, border_radius=12)

        # Header
        total_points = 0
        if self._own_state and hasattr(self._own_state, 'connectivity'):
            try:
                conn = self._own_state.connectivity()
                for t in self._tickets:
                    total_points += t.points(conn)
            except Exception:
                pass
        header_str = f"Your Tickets ({n_tickets})"
        if total_points != 0:
            header_str += f"  —  net {'+' if total_points > 0 else ''}{total_points} pts"
        header_surf = header_font.render(header_str, True, (40, 40, 60))
        self._screen.blit(header_surf, (panel_x + padding, panel_y + 10))

        # Ticket list
        y = panel_y + header_h
        max_y = panel_y + panel_h - 30
        for ticket in self._tickets:
            if y >= max_y:
                remaining = n_tickets - self._tickets.index(ticket)
                more = font.render(f"... and {remaining} more", True, (120, 120, 140))
                self._screen.blit(more, (panel_x + padding, y))
                break

            text_str = ticket.text if isinstance(ticket.text, str) else str(ticket)
            color = self._get_ticket_color(ticket)

            # Show points next to each ticket
            pts_str = ""
            try:
                if self._own_state and hasattr(self._own_state, 'connectivity'):
                    conn = self._own_state.connectivity()
                    pts = ticket.points(conn)
                    pts_str = f"  [{'+' if pts > 0 else ''}{pts}]"
            except Exception:
                pass

            full_text = text_str + pts_str
            text_surf = font.render(full_text, True, color)
            self._screen.blit(text_surf, (panel_x + padding, y))
            y += line_height

        # Footer
        close_text = "Click anywhere to close"
        close_surf = font.render(close_text, True, (120, 120, 140))
        close_rect = close_surf.get_rect(centerx=panel_x + panel_w // 2, bottom=panel_y + panel_h - 6)
        self._screen.blit(close_surf, close_rect)

    def _render_action_buttons(self) -> None:
        """No longer renders buttons - actions are done by clicking objects directly."""
        pass  # Buttons removed - click routes/cards/tickets directly

    def _render_waiting_indicator(self) -> None:
        """Render indicator showing what we're waiting for."""
        if not self._assets or not self._screen or not self._waiting_for:
            return

        # Map waiting_for to user-friendly messages
        messages = {
            "next_turn": "Click: Route to claim | Cards to draw | Tickets panel for tickets",
            "draw_slot": "Click a card to draw",
            "claimed_route": "Click a route to claim",
            "initial_claim_cards": "Select cards and press Enter",
            "additional_cards": "Select additional cards or press Escape to abandon",
        }

        message = messages.get(self._waiting_for, self._waiting_for)

        font = self._assets.get_font("default")
        text = font.render(message, True, Colors.TEXT_DARK)
        text_rect = text.get_rect(center=(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 20))

        # Draw background
        bg_rect = text_rect.inflate(30, 12)
        pygame.draw.rect(self._screen, (255, 255, 200), bg_rect, border_radius=6)
        pygame.draw.rect(self._screen, Colors.SELECTED, bg_rect, 2, border_radius=6)

        self._screen.blit(text, text_rect)

    def _render_game_over_overlay(self) -> None:
        """Render a semi-transparent overlay with game results."""
        if not self._screen or not self._assets:
            return

        # Semi-transparent dark overlay
        overlay = pygame.Surface((self.WINDOW_WIDTH, self.WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self._screen.blit(overlay, (0, 0))

        # Banner box
        box_w, box_h = 500, 40 + len(self._game_over_text) * 32
        box_x = (self.WINDOW_WIDTH - box_w) // 2
        box_y = (self.WINDOW_HEIGHT - box_h) // 2
        pygame.draw.rect(self._screen, (245, 245, 250), (box_x, box_y, box_w, box_h), border_radius=12)
        pygame.draw.rect(self._screen, Colors.SELECTED, (box_x, box_y, box_w, box_h), 3, border_radius=12)

        font = self._assets.get_font("default")
        y = box_y + 20
        for line in self._game_over_text:
            if not line:
                y += 16
                continue
            text = font.render(line, True, Colors.TEXT_DARK)
            text_rect = text.get_rect(centerx=self.WINDOW_WIDTH // 2, top=y)
            self._screen.blit(text, text_rect)
            y += 32

    def _process_events(self) -> None:
        """Process Pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                self._input_queue.put(("quit", None))
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self._handle_click(event.pos)
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event.key)

    def _handle_click(self, pos: tuple) -> None:
        """Handle mouse click."""
        x, y = pos

        # If tickets overlay is showing, any click closes it
        if self._show_tickets_overlay:
            self._show_tickets_overlay = False
            return

        # Check face-up cards - for drawing cards or choosing turn
        if self._face_up_cards_view:
            slot = self._face_up_cards_view.handle_click(x, y)
            if slot is not None:
                if slot == constants.TICKETS_SLOT:
                    # Clicking ticket bar draws tickets
                    if self._waiting_for == "next_turn":
                        self._input_queue.put(("turn", TurnKind.DRAW_TICKETS))
                elif self._waiting_for == "next_turn":
                    # Clicking on cards/deck starts draw cards action
                    self._input_queue.put(("turn", TurnKind.DRAW_CARDS))
                    self._pending_slot = slot  # Remember which slot was clicked
                elif self._waiting_for == "draw_slot":
                    self._input_queue.put(("draw_slot", slot))
                return

        # Check map for route selection - for claiming or choosing turn
        if self._map_view:
            route = self._map_view.handle_click(x, y)
            if route:
                if self._waiting_for == "next_turn":
                    # Check if player can actually claim this route before committing
                    if self._own_state and self._own_state.possible_claim_cards(route):
                        self._selected_route = route
                        self._input_queue.put(("turn", TurnKind.CLAIM_ROUTE))
                    else:
                        # Show error but don't consume the turn
                        route_name = f"{route.station1.name} - {route.station2.name}"
                        color_str = route.color.name if route.color else "any color"
                        self.receive_info(f"Not enough cards to claim {route_name} (need {route.length} {color_str})")
                elif self._waiting_for == "claimed_route":
                    self._selected_route = route
                    self._input_queue.put(("route", route))
                return

        # Check tickets panel click (left or overflow right) — opens the view overlay.
        # Drawing tickets is done via the ticket gauge bar on the right side.
        tickets_rect = pygame.Rect(5, self.WINDOW_HEIGHT - 160, self.LEFT_PANEL_WIDTH - 10, 150)
        overflow_rect = getattr(self, '_tickets_overflow_rect', None)
        if tickets_rect.collidepoint(x, y) or (overflow_rect and overflow_rect.collidepoint(x, y)):
            if self._tickets:
                self._show_tickets_overlay = True
            return

        # Check hand for card selection
        if self._hand_view and self._waiting_for in ("initial_claim_cards", "additional_cards"):
            card = self._hand_view.handle_click(x, y)
            if card:
                # Toggle card selection
                if self._selected_cards.count_of(card) > 0:
                    self._selected_cards = self._selected_cards.difference(SortedBag.of(card))
                else:
                    self._selected_cards = self._selected_cards.union(SortedBag.of(card))

    def _handle_key(self, key: int) -> None:
        """Handle key press."""
        if key == pygame.K_1 and self._waiting_for == "next_turn":
            self._input_queue.put(("turn", TurnKind.DRAW_TICKETS))
        elif key == pygame.K_2 and self._waiting_for == "next_turn":
            self._input_queue.put(("turn", TurnKind.DRAW_CARDS))
        elif key == pygame.K_3 and self._waiting_for == "next_turn":
            self._input_queue.put(("turn", TurnKind.CLAIM_ROUTE))
        elif key == pygame.K_RETURN:
            if self._waiting_for in ("initial_claim_cards", "additional_cards"):
                self._input_queue.put(("cards", self._selected_cards))
                self._selected_cards = SortedBag()
        elif key == pygame.K_ESCAPE:
            if self._waiting_for == "additional_cards":
                self._input_queue.put(("cards", SortedBag()))

    def _wait_for_input(self, input_type: str, prompt: str = "") -> any:
        """Wait for user input of the specified type."""
        self._waiting_for = input_type

        while self._running:
            self._process_events()
            self._render()
            self._clock.tick(60)

            try:
                result = self._input_queue.get_nowait()
                if result[0] == "quit":
                    raise SystemExit("User quit")
                if result[0] == input_type or result[0] in ("turn", "draw_slot", "route", "cards"):
                    self._waiting_for = None
                    return result[1]
            except queue.Empty:
                pass

        raise SystemExit("Game window closed")

    # Player protocol implementation

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        """Initialize the player with their ID and all player names."""
        self._own_id = own_id
        self._player_names = player_names
        # Create Info generators for each player
        for pid, name in player_names.items():
            self._player_infos[pid] = Info(name)
        self._init_pygame()
        self._update_window_title()

    def _show_player_switch_overlay(self) -> None:
        """Show overlay prompting to switch players (for shared mode)."""
        if not self._shared_mode or not self._screen:
            return

        name = self._player_names.get(self._own_id, f"Player {self._own_id.value}")

        # Create semi-transparent overlay
        overlay = pygame.Surface((self.WINDOW_WIDTH, self.WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self._screen.blit(overlay, (0, 0))

        # Draw message box
        box_width, box_height = 400, 200
        box_x = (self.WINDOW_WIDTH - box_width) // 2
        box_y = (self.WINDOW_HEIGHT - box_height) // 2

        pygame.draw.rect(self._screen, Colors.PANEL_BG, (box_x, box_y, box_width, box_height), border_radius=12)

        # Get player color
        player_color = Colors.for_player(self._own_id.value)
        pygame.draw.rect(self._screen, player_color, (box_x, box_y, box_width, 50), border_top_left_radius=12, border_top_right_radius=12)

        # Title
        title_font = self._assets.get_font("large")
        title = title_font.render(f"{name}'s Turn", True, Colors.TEXT_LIGHT)
        title_rect = title.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 25))
        self._screen.blit(title, title_rect)

        # Instructions
        font = self._assets.get_font("default")
        text1 = font.render("Please hand the computer to", True, Colors.TEXT_DARK)
        text2 = font.render(name, True, player_color)
        text3 = font.render("Press SPACE to continue", True, Colors.TEXT_MUTED)

        self._screen.blit(text1, text1.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 90)))
        self._screen.blit(text2, text2.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 120)))
        self._screen.blit(text3, text3.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 160)))

        pygame.display.flip()

        # Wait for space key
        waiting = True
        while waiting and self._running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False
                    waiting = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        waiting = False
            self._clock.tick(30)

    def _show_ticket_selection_dialog(self, tickets: List[Ticket], min_keep: int, title: str) -> SortedBag[Ticket]:
        """Show a dialog for selecting tickets to keep."""
        if not self._screen or not tickets:
            return SortedBag.from_iterable(tickets)

        # Track which tickets are selected (all selected by default)
        selected = [True] * len(tickets)

        # Dialog dimensions
        box_width = 500
        ticket_height = 40
        box_height = 120 + len(tickets) * ticket_height
        box_x = (self.WINDOW_WIDTH - box_width) // 2
        box_y = (self.WINDOW_HEIGHT - box_height) // 2

        waiting = True
        while waiting and self._running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False
                    waiting = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_x, mouse_y = event.pos
                    # Check if clicking on a ticket checkbox
                    for i in range(len(tickets)):
                        ticket_y = box_y + 60 + i * ticket_height
                        checkbox_rect = pygame.Rect(box_x + 20, ticket_y + 8, 24, 24)
                        if checkbox_rect.collidepoint(mouse_x, mouse_y):
                            # Toggle selection if we can
                            if selected[i]:
                                # Can only deselect if we still have enough
                                if sum(selected) > min_keep:
                                    selected[i] = False
                            else:
                                selected[i] = True

                    # Check confirm button
                    confirm_rect = pygame.Rect(box_x + box_width // 2 - 60, box_y + box_height - 50, 120, 36)
                    if confirm_rect.collidepoint(mouse_x, mouse_y):
                        if sum(selected) >= min_keep:
                            waiting = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        if sum(selected) >= min_keep:
                            waiting = False

            # Render dialog on dark background (don't use _render which might show wrong player data)
            self._screen.fill((30, 30, 40))  # Dark background

            # Show player indicator
            player_name = self._player_names.get(self._own_id, "Player")
            player_color = Colors.for_player(self._own_id.value) if self._own_id else Colors.INFO_POSITIVE
            indicator_font = self._assets.get_font("large")
            indicator_text = indicator_font.render(f"{player_name}'s Selection", True, player_color)
            self._screen.blit(indicator_text, indicator_text.get_rect(center=(self.WINDOW_WIDTH // 2, 30)))

            # Draw dialog box
            pygame.draw.rect(self._screen, Colors.PANEL_BG,
                           (box_x, box_y, box_width, box_height), border_radius=12)
            pygame.draw.rect(self._screen, Colors.BORDER,
                           (box_x, box_y, box_width, box_height), 2, border_radius=12)

            # Title bar
            player_color = Colors.for_player(self._own_id.value) if self._own_id else Colors.INFO_POSITIVE
            pygame.draw.rect(self._screen, player_color,
                           (box_x, box_y, box_width, 45),
                           border_top_left_radius=12, border_top_right_radius=12)

            title_font = self._assets.get_font("large")
            title_text = title_font.render(title, True, Colors.TEXT_LIGHT)
            title_rect = title_text.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 22))
            self._screen.blit(title_text, title_rect)

            # Instructions
            font = self._assets.get_font("default")
            small_font = self._assets.get_font("small")
            instruction = small_font.render(f"Select at least {min_keep} ticket(s). Click to toggle.", True, Colors.TEXT_MUTED)
            self._screen.blit(instruction, instruction.get_rect(center=(self.WINDOW_WIDTH // 2, box_y + 52)))

            # Draw tickets with checkboxes
            for i, ticket in enumerate(tickets):
                ticket_y = box_y + 60 + i * ticket_height

                # Checkbox
                checkbox_rect = pygame.Rect(box_x + 20, ticket_y + 8, 24, 24)
                pygame.draw.rect(self._screen, Colors.TEXT_LIGHT, checkbox_rect, border_radius=4)
                pygame.draw.rect(self._screen, Colors.BORDER, checkbox_rect, 2, border_radius=4)

                if selected[i]:
                    # Draw checkmark
                    pygame.draw.line(self._screen, Colors.INFO_POSITIVE,
                                   (checkbox_rect.x + 5, checkbox_rect.y + 12),
                                   (checkbox_rect.x + 10, checkbox_rect.y + 18), 3)
                    pygame.draw.line(self._screen, Colors.INFO_POSITIVE,
                                   (checkbox_rect.x + 10, checkbox_rect.y + 18),
                                   (checkbox_rect.x + 19, checkbox_rect.y + 6), 3)

                # Ticket text
                text_str = ticket.text if isinstance(ticket.text, str) else str(ticket)
                if len(text_str) > 45:
                    text_str = text_str[:42] + "..."

                text_color = Colors.TEXT_DARK if selected[i] else Colors.TEXT_MUTED
                ticket_text = font.render(text_str, True, text_color)
                self._screen.blit(ticket_text, (box_x + 55, ticket_y + 10))

            # Confirm button
            num_selected = sum(selected)
            can_confirm = num_selected >= min_keep
            confirm_rect = pygame.Rect(box_x + box_width // 2 - 60, box_y + box_height - 50, 120, 36)

            button_color = Colors.INFO_POSITIVE if can_confirm else Colors.TEXT_MUTED
            pygame.draw.rect(self._screen, button_color, confirm_rect, border_radius=8)

            confirm_text = font.render(f"Keep {num_selected}", True, Colors.TEXT_LIGHT)
            self._screen.blit(confirm_text, confirm_text.get_rect(center=confirm_rect.center))

            pygame.display.flip()
            self._clock.tick(30)

        # Return selected tickets
        kept_tickets = [t for i, t in enumerate(tickets) if selected[i]]
        return SortedBag.from_iterable(kept_tickets)

    def _show_card_options_dialog(self, options: List[SortedBag[Card]], title: str,
                                   allow_cancel: bool = False) -> Optional[SortedBag[Card]]:
        """Show a scrollable dialog for selecting from card options, with hand displayed."""
        if not self._screen or not options:
            return options[0] if options else SortedBag()

        selected_index = 0
        scroll_offset = 0  # pixel offset for scrolling

        # Layout: hand summary on left, options dialog on right
        hand_panel_w = 200
        hand_panel_x = 30
        hand_panel_y = 60

        # Dialog dimensions
        box_width = 550
        option_height = 60
        header_height = 70  # title + instructions
        button_height = 50
        max_options_visible_h = self.WINDOW_HEIGHT - 80 - header_height - button_height
        total_options_h = len(options) * option_height
        options_area_h = min(total_options_h, max_options_visible_h)
        box_height = header_height + options_area_h + button_height
        box_x = hand_panel_x + hand_panel_w + 30
        box_y = (self.WINDOW_HEIGHT - box_height) // 2

        max_scroll = max(0, total_options_h - options_area_h)

        # Build hand summary: count of each card type
        hand_counts = []
        if self._own_state:
            from ..game.card import Card as CardEnum
            for card in CardEnum:
                count = self._own_state.cards().count_of(card)
                if count > 0:
                    hand_counts.append((card, count))

        waiting = True
        while waiting and self._running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False
                    waiting = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_x, mouse_y = event.pos
                    # Scroll with mouse wheel
                    if event.button == 4:  # scroll up
                        scroll_offset = max(0, scroll_offset - 40)
                    elif event.button == 5:  # scroll down
                        scroll_offset = min(max_scroll, scroll_offset + 40)
                    elif event.button == 1:
                        # Check if clicking on a visible option
                        options_top = box_y + header_height
                        options_bottom = options_top + options_area_h
                        if options_top <= mouse_y <= options_bottom and box_x <= mouse_x <= box_x + box_width:
                            # Find which option was clicked
                            relative_y = mouse_y - options_top + scroll_offset
                            idx = int(relative_y // option_height)
                            if 0 <= idx < len(options):
                                option_rect = pygame.Rect(box_x + 20, 0, box_width - 40, option_height - 5)
                                if box_x + 20 <= mouse_x <= box_x + box_width - 20:
                                    selected_index = idx
                                    # Confirm on double-click is natural but single click to select

                        # Check confirm button
                        confirm_x = box_x + box_width - 140 if allow_cancel else box_x + box_width // 2 - 60
                        btn_y = box_y + box_height - button_height + 7
                        confirm_rect = pygame.Rect(confirm_x, btn_y, 120, 36)
                        if confirm_rect.collidepoint(mouse_x, mouse_y):
                            waiting = False

                        # Check cancel button
                        if allow_cancel:
                            cancel_rect = pygame.Rect(box_x + 20, btn_y, 100, 36)
                            if cancel_rect.collidepoint(mouse_x, mouse_y):
                                return None

                elif event.type == pygame.MOUSEWHEEL:
                    scroll_offset = max(0, min(max_scroll, scroll_offset - event.y * 40))

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        waiting = False
                    elif event.key == pygame.K_ESCAPE and allow_cancel:
                        return None
                    elif event.key == pygame.K_UP:
                        selected_index = max(0, selected_index - 1)
                        # Auto-scroll to keep selection visible
                        sel_top = selected_index * option_height
                        if sel_top < scroll_offset:
                            scroll_offset = sel_top
                    elif event.key == pygame.K_DOWN:
                        selected_index = min(len(options) - 1, selected_index + 1)
                        sel_bottom = (selected_index + 1) * option_height
                        if sel_bottom > scroll_offset + options_area_h:
                            scroll_offset = sel_bottom - options_area_h

            # --- Render ---
            self._screen.fill((30, 30, 40))

            font = self._assets.get_font("default")
            small_font = self._assets.get_font("small")
            title_font = self._assets.get_font("large")
            player_color = Colors.for_player(self._own_id.value) if self._own_id else Colors.INFO_POSITIVE

            # === Hand panel (left side) ===
            hand_h = 50 + len(hand_counts) * 32 + 10
            pygame.draw.rect(self._screen, Colors.PANEL_BG,
                           (hand_panel_x, hand_panel_y, hand_panel_w, hand_h), border_radius=10)
            pygame.draw.rect(self._screen, Colors.BORDER,
                           (hand_panel_x, hand_panel_y, hand_panel_w, hand_h), 2, border_radius=10)
            # Hand title
            pygame.draw.rect(self._screen, player_color,
                           (hand_panel_x, hand_panel_y, hand_panel_w, 35),
                           border_top_left_radius=10, border_top_right_radius=10)
            hand_title = small_font.render("Your Hand", True, Colors.TEXT_LIGHT)
            self._screen.blit(hand_title, hand_title.get_rect(
                center=(hand_panel_x + hand_panel_w // 2, hand_panel_y + 17)))

            # Card counts with colored squares
            for ci, (card, count) in enumerate(hand_counts):
                cy = hand_panel_y + 45 + ci * 32
                card_color = Colors.for_card(card.name)
                # Color swatch
                pygame.draw.rect(self._screen, card_color,
                               (hand_panel_x + 15, cy, 22, 22), border_radius=4)
                pygame.draw.rect(self._screen, (60, 60, 60),
                               (hand_panel_x + 15, cy, 22, 22), 1, border_radius=4)
                # Label
                label = card.name.capitalize()
                if card.name == "LOCOMOTIVE":
                    label = "Loco"
                card_text = font.render(f"{label}: {count}", True, Colors.TEXT_DARK)
                self._screen.blit(card_text, (hand_panel_x + 45, cy + 2))

            total = sum(c for _, c in hand_counts)
            total_text = small_font.render(f"Total: {total} cards", True, Colors.TEXT_MUTED)
            self._screen.blit(total_text, total_text.get_rect(
                center=(hand_panel_x + hand_panel_w // 2, hand_panel_y + hand_h - 12)))

            # === Options dialog (right side) ===
            pygame.draw.rect(self._screen, Colors.PANEL_BG,
                           (box_x, box_y, box_width, box_height), border_radius=12)
            pygame.draw.rect(self._screen, Colors.BORDER,
                           (box_x, box_y, box_width, box_height), 2, border_radius=12)

            # Title bar
            pygame.draw.rect(self._screen, player_color,
                           (box_x, box_y, box_width, 45),
                           border_top_left_radius=12, border_top_right_radius=12)
            title_text = title_font.render(title, True, Colors.TEXT_LIGHT)
            self._screen.blit(title_text, title_text.get_rect(
                center=(box_x + box_width // 2, box_y + 22)))

            # Instructions
            instr_text = "Click or ↑↓ + Enter. Scroll for more."
            if allow_cancel:
                instr_text += " Esc to abandon."
            instruction = small_font.render(instr_text, True, Colors.TEXT_MUTED)
            self._screen.blit(instruction, instruction.get_rect(
                center=(box_x + box_width // 2, box_y + 55)))

            # === Scrollable options area (clipped) ===
            options_top = box_y + header_height
            clip_rect = pygame.Rect(box_x, options_top, box_width, options_area_h)
            self._screen.set_clip(clip_rect)

            for i, option in enumerate(options):
                oy = options_top + i * option_height - scroll_offset
                # Skip if fully outside visible area
                if oy + option_height < options_top or oy > options_top + options_area_h:
                    continue
                option_rect = pygame.Rect(box_x + 20, oy, box_width - 40, option_height - 5)

                if i == selected_index:
                    pygame.draw.rect(self._screen, Colors.SELECTED, option_rect, border_radius=6)
                    pygame.draw.rect(self._screen, player_color, option_rect, 2, border_radius=6)
                else:
                    pygame.draw.rect(self._screen, (240, 240, 240), option_rect, border_radius=6)
                    pygame.draw.rect(self._screen, Colors.BORDER, option_rect, 1, border_radius=6)

                # Option text with wrapping
                option_str = str(option) if not option.is_empty() else "(empty)"
                text_color = Colors.TEXT_DARK
                max_width = option_rect.width - 20

                words = option_str.replace('{', '').replace('}', '').split(', ')
                lines = []
                current_line = ""
                for word in words:
                    test_line = current_line + (", " if current_line else "") + word
                    if font.size(test_line)[0] <= max_width:
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line)
                        current_line = word
                if current_line:
                    lines.append(current_line)

                line_height = font.get_height()
                start_y = option_rect.y + (option_rect.height - len(lines) * line_height) // 2
                for j, line in enumerate(lines):
                    line_text = font.render(line, True, text_color)
                    self._screen.blit(line_text, (option_rect.x + 10, start_y + j * line_height))

            # Reset clip
            self._screen.set_clip(None)

            # Scroll indicator if needed
            if max_scroll > 0:
                bar_x = box_x + box_width - 10
                bar_h = max(20, int(options_area_h * options_area_h / total_options_h))
                bar_y = options_top + int(scroll_offset / max_scroll * (options_area_h - bar_h))
                pygame.draw.rect(self._screen, (150, 150, 160),
                               (bar_x, bar_y, 6, bar_h), border_radius=3)

            # === Buttons ===
            btn_y = box_y + box_height - button_height + 7
            if allow_cancel:
                cancel_rect = pygame.Rect(box_x + 20, btn_y, 100, 36)
                pygame.draw.rect(self._screen, Colors.INFO_NEGATIVE, cancel_rect, border_radius=8)
                cancel_text = font.render("Abandon", True, Colors.TEXT_LIGHT)
                self._screen.blit(cancel_text, cancel_text.get_rect(center=cancel_rect.center))

            confirm_x = box_x + box_width - 140 if allow_cancel else box_x + box_width // 2 - 60
            confirm_rect = pygame.Rect(confirm_x, btn_y, 120, 36)
            pygame.draw.rect(self._screen, Colors.INFO_POSITIVE, confirm_rect, border_radius=8)
            confirm_text = font.render("Confirm", True, Colors.TEXT_LIGHT)
            self._screen.blit(confirm_text, confirm_text.get_rect(center=confirm_rect.center))

            # Option counter
            counter = small_font.render(f"{selected_index + 1}/{len(options)}", True, Colors.TEXT_MUTED)
            self._screen.blit(counter, counter.get_rect(
                center=(box_x + box_width // 2, btn_y + 18)))

            pygame.display.flip()
            self._clock.tick(30)

        return options[selected_index]

    def receive_info(self, info: str) -> None:
        """Receive an informational message about the game."""
        self._messages.append(info)
        if len(self._messages) > 100:
            self._messages = self._messages[-50:]

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        """Update the player with the current game state."""
        self._game_state = new_state
        self._own_state = own_state

        # Update map view with claimed routes
        if self._map_view:
            claimed = {}
            for pid in PlayerId:
                for route in new_state.player_state(pid).routes:
                    claimed[route] = pid
            self._map_view.set_claimed_routes(claimed)

        # Render immediately
        self._process_events()
        self._render()

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        """Provide the initial tickets for the player to choose from."""
        self._initial_tickets = tickets

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        """Choose which initial tickets to keep (at least 3)."""
        if not self._initial_tickets:
            return SortedBag()

        # In shared mode, show player switch overlay first
        if self._shared_mode:
            self._show_player_switch_overlay()

        # Show ticket selection dialog - must keep at least 3
        kept = self._show_ticket_selection_dialog(
            list(self._initial_tickets),
            min_keep=3,
            title="Choose Initial Tickets"
        )

        # Store tickets for display
        self._tickets = list(kept)

        # Generate proper message using Info
        if self._own_id and self._own_id in self._player_infos:
            info = self._player_infos[self._own_id]
            self.receive_info(info.kept_tickets(len(kept)).strip())

        return kept

    def next_turn(self) -> TurnKind:
        """Choose what action to take this turn."""
        # In shared mode, show player switch overlay
        if self._shared_mode:
            self._update_window_title()
            self._show_player_switch_overlay()

        # Generate proper "your turn" message using Info
        if self._own_id and self._own_id in self._player_infos:
            info = self._player_infos[self._own_id]
            self.receive_info(info.can_play().strip())

        result = self._wait_for_input("next_turn")
        print(f"[GUI] next_turn() -> {result}")
        return result

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        """Choose which tickets to keep when drawing tickets mid-game."""
        # Show ticket selection dialog - must keep at least 1
        kept = self._show_ticket_selection_dialog(
            list(options),
            min_keep=1,
            title="Choose Tickets to Keep"
        )

        # Add to existing tickets
        self._tickets.extend(list(kept))

        # Generate proper message
        if self._own_id and self._own_id in self._player_infos:
            info = self._player_infos[self._own_id]
            self.receive_info(info.kept_tickets(len(kept)).strip())

        return kept

    def draw_slot(self) -> int:
        """Choose which card slot to draw from."""
        # If user already clicked a card/deck to start drawing, use that slot
        if self._pending_slot is not None:
            slot = self._pending_slot
            self._pending_slot = None
            return slot
        self.receive_info("Click a face-up card or the deck")
        return self._wait_for_input("draw_slot")

    def claimed_route(self) -> Route:
        """Choose which route to claim."""
        # If user already clicked a route to start claiming, use that
        if self._selected_route is not None:
            print(f"[GUI] claimed_route() -> {self._selected_route} (cached)")
            return self._selected_route
        self.receive_info("Click a route on the map to claim it")
        route = self._wait_for_input("claimed_route")
        self._selected_route = route
        print(f"[GUI] claimed_route() -> {route} (from input)")
        return route

    def initial_claim_cards(self) -> SortedBag[Card]:
        """Choose the initial cards to use for claiming the route."""
        print(f"[GUI] initial_claim_cards() selected_route={self._selected_route} own_state={self._own_state is not None}")
        if not self._selected_route or not self._own_state:
            print(f"[GUI] initial_claim_cards() -> EMPTY (no route or state)")
            return SortedBag()

        options = self._own_state.possible_claim_cards(self._selected_route)
        print(f"[GUI] initial_claim_cards() -> {len(options)} options for {self._selected_route}")
        if not options:
            print(f"[GUI] initial_claim_cards() -> EMPTY (no valid card combos)")
            route_name = f"{self._selected_route.station1.name} - {self._selected_route.station2.name}"
            color_str = self._selected_route.color.name if self._selected_route.color else "any color"
            self.receive_info(f"Not enough cards to claim {route_name} (need {self._selected_route.length} {color_str})")
            return SortedBag()

        # If only one option, use it automatically
        if len(options) == 1:
            return options[0]

        # Show card selection dialog
        route_name = f"{self._selected_route.station1.name} - {self._selected_route.station2.name}"
        result = self._show_card_options_dialog(options, f"Claim {route_name}")
        return result if result else options[0]

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        """Choose additional cards for a tunnel claim, or abandon."""
        if not options:
            return SortedBag()

        # Show card selection dialog with abandon option
        result = self._show_card_options_dialog(options, "Tunnel: Extra Cards", allow_cancel=True)

        if result is None:
            self.receive_info("Tunnel claim abandoned")
            return SortedBag()  # Abandon

        return result

    def run_event_loop(self) -> None:
        """Run the Pygame event loop (call after game ends to keep window open)."""
        # Collect end-game messages (longest trail, winner) for the overlay
        # These are the last few messages sent by Game.play() after final scoring
        end_messages = []
        for msg in reversed(self._messages):
            # Stop collecting once we hit a non-end-game message
            if any(kw in msg.lower() for kw in ["wins", "won", "remporte", "trail", "bonus", "draw", "tie", "longest"]):
                end_messages.insert(0, msg)
            elif end_messages:
                break
        if not end_messages:
            end_messages = self._messages[-3:] if self._messages else ["Game Over!"]

        self._game_over = True
        self._game_over_text = end_messages + ["", "Close window to exit."]

        while self._running:
            self._process_events()
            self._render()
            self._clock.tick(60)

        pygame.quit()
