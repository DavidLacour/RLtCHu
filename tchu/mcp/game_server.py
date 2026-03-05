"""
FastMCP Server for tCHu game - allows VLMs to play via tool calls with real screenshots.

Usage:
    # Run directly:
    python -m tchu.mcp.game_server

    # Or with fastmcp CLI:
    fastmcp run tchu/mcp/game_server.py:mcp

The server exposes game actions as MCP tools and provides real GUI screenshots
so VLMs can see the actual game board and make decisions visually.
"""

import io
import json
import random
import threading
import queue
import base64
from typing import Optional, Dict, List, Any
from dataclasses import dataclass

from fastmcp import FastMCP
from fastmcp.utilities.types import Image

# Game imports
from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.ticket import Ticket
from tchu.game.card import Card
from tchu.game.route import Route
from tchu.game.sorted_bag import SortedBag
from tchu.game.game import Game
from tchu.game import ch_map, constants


# ---------------------------------------------------------------------------
# Headless GUI Renderer - renders the real game interface to an image buffer
# ---------------------------------------------------------------------------

class HeadlessRenderer:
    """
    Renders the full game GUI to an off-screen surface and returns PNG bytes.

    Uses the same rendering code as the real GraphicalPlayer so the VLM sees
    the exact same map, cards, routes, and player info panels.
    """

    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 820
    LEFT_PANEL_WIDTH = 220
    RIGHT_PANEL_WIDTH = 120
    MAP_X = 230
    MAP_Y = 10

    def __init__(self):
        self._surface: Optional[Any] = None
        self._assets = None
        self._map_view = None
        self._face_up_cards_view = None
        self._hand_view = None
        self._initialized = False
        self._pygame = None

    def _ensure_init(self):
        """Lazy-init pygame for off-screen rendering.

        If pygame is already initialized (e.g. by GraphicalPlayer), reuse it
        without touching SDL_VIDEODRIVER — we only need an off-screen Surface.
        """
        if self._initialized:
            return

        import os
        import pygame
        self._pygame = pygame

        if not pygame.get_init():
            # No display yet — use headless mode
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
            pygame.init()
            pygame.font.init()
        elif not pygame.font.get_init():
            pygame.font.init()

        # Create an off-screen surface (no visible window)
        self._surface = pygame.Surface((self.WINDOW_WIDTH, self.WINDOW_HEIGHT))

        from tchu.gui.assets import Assets
        from tchu.gui.map_view import MapView
        from tchu.gui.cards_view import FaceUpCardsView, HandView
        from tchu.gui.colors import Colors

        self._Colors = Colors

        assets = Assets.get()
        assets.init()
        self._assets = assets

        map_width = self.WINDOW_WIDTH - self.LEFT_PANEL_WIDTH - self.RIGHT_PANEL_WIDTH - 40
        map_scale = map_width / 1120

        self._map_view = MapView(x=self.MAP_X, y=self.MAP_Y, scale=map_scale)

        cards_x = self.MAP_X + int(map_width) + 10
        self._face_up_cards_view = FaceUpCardsView(x=cards_x, y=10)
        self._face_up_cards_view.init_card_surfaces()
        self._hand_view = HandView(x=self.MAP_X, y=self.WINDOW_HEIGHT - 130)
        self._hand_view.init_card_surfaces()

        self._initialized = True

    def render(
        self,
        game_state: PublicGameState,
        own_state: PlayerState,
        own_id: PlayerId,
        player_names: Dict[PlayerId, str],
        tickets: List[Ticket],
        messages: List[str],
    ) -> bytes:
        """Render the current game state and return PNG bytes."""
        self._ensure_init()

        pygame = self._pygame
        Colors = self._Colors
        surface = self._surface

        surface.fill(Colors.BACKGROUND)

        # --- Left panel: player info + messages ---
        self._render_left_panel(
            surface, game_state, own_id, player_names, messages
        )

        # --- Map ---
        if self._map_view:
            claimed = {}
            for pid in PlayerId:
                for route in game_state.player_state(pid).routes:
                    claimed[route] = pid
            self._map_view.set_claimed_routes(claimed)
            map_surface = self._map_view.render()
            surface.blit(map_surface, (self._map_view.x, self._map_view.y))

        # --- Face-up cards ---
        if self._face_up_cards_view and game_state:
            cs = game_state.card_state
            self._face_up_cards_view.set_face_up_cards(list(cs.face_up_cards))
            self._face_up_cards_view.set_deck_and_discard_size(
                cs.deck_size, cs.discards_size
            )
            self._face_up_cards_view.set_tickets_count(game_state.tickets_count)
            self._face_up_cards_view.set_can_draw_tickets(
                game_state.can_draw_tickets()
            )
            self._face_up_cards_view.set_can_draw(game_state.can_draw_cards())
            self._face_up_cards_view.render(surface)

        # --- Player hand ---
        if self._hand_view and own_state:
            self._hand_view.set_cards(own_state.cards())
            self._hand_view.set_selected_cards(SortedBag())
            self._hand_view.render(surface)

        # --- Tickets at bottom-left ---
        self._render_tickets(surface, tickets, own_state, game_state)

        # Convert surface to PNG bytes
        buf = io.BytesIO()
        pygame.image.save(surface, buf, "screenshot.png")
        return buf.getvalue()

    # -- helper renderers mirroring GraphicalPlayer --

    def _render_left_panel(self, surface, game_state, own_id, player_names, messages):
        pygame = self._pygame
        Colors = self._Colors

        panel_x = 5
        panel_width = self.LEFT_PANEL_WIDTH - 10
        font = self._assets.get_font("default")
        small_font = self._assets.get_font("small")
        y = 10

        for pid in PlayerId:
            name = player_names.get(pid, f"Player {pid.value}")
            is_current = game_state and game_state.current_player_id == pid
            is_self = pid == own_id
            player_color = Colors.for_player(pid.value)
            player_light = Colors.for_player_light(pid.value)
            panel_height = 130

            pygame.draw.rect(surface, Colors.PANEL_BG,
                             (panel_x, y, panel_width, panel_height), border_radius=8)
            header_color = player_color if is_current else player_light
            pygame.draw.rect(surface, header_color,
                             (panel_x, y, panel_width, 28),
                             border_top_left_radius=8, border_top_right_radius=8)
            if is_current:
                pygame.draw.rect(surface, (255, 215, 0),
                                 (panel_x, y, panel_width, panel_height), 3, border_radius=8)

            circle_x = panel_x + 15
            pygame.draw.circle(surface, player_color, (circle_x, y + 14), 8)
            if is_self:
                pygame.draw.circle(surface, (255, 255, 255), (circle_x, y + 14), 4)

            name_label = f"{name}" + (" (You)" if is_self else "")
            text_color = Colors.TEXT_LIGHT if is_current else Colors.TEXT_DARK
            name_text = font.render(name_label, True, text_color)
            surface.blit(name_text, (panel_x + 28, y + 6))

            stats_y = y + 35
            if game_state:
                from tchu.gui.strings import Strings
                ps = game_state.player_state(pid)
                car_count = (ps.car_count()
                             if callable(getattr(ps, 'car_count', None))
                             else 40 - sum(r.length for r in ps.routes))
                points = ps.claim_points()
                stats_lines = [
                    f"\u2013 {ps.ticket_count} ticket{Strings.plural(ps.ticket_count)},",
                    f"\u2013 {ps.card_count} card{Strings.plural(ps.card_count)},",
                    f"\u2013 {car_count} car{Strings.plural(car_count)},",
                    f"\u2013 {points} point{Strings.plural(points)}.",
                ]
                for i, line in enumerate(stats_lines):
                    stat_text = small_font.render(line, True, Colors.TEXT_DARK)
                    surface.blit(stat_text, (panel_x + 10, stats_y + i * 18))

            y += panel_height + 10

        # Messages
        msg_panel_height = self.WINDOW_HEIGHT - y - 150
        pygame.draw.rect(surface, Colors.PANEL_BG,
                         (panel_x, y, panel_width, msg_panel_height), border_radius=8)
        pygame.draw.rect(surface, Colors.PANEL_HEADER,
                         (panel_x, y, panel_width, 25),
                         border_top_left_radius=8, border_top_right_radius=8)
        title = font.render("Messages", True, Colors.TEXT_DARK)
        surface.blit(title, (panel_x + 10, y + 4))

        msg_y = y + 30
        max_y = y + msg_panel_height - 5
        max_text_width = panel_width - 16
        available_lines = (msg_panel_height - 35) // 16
        messages_to_show = min(len(messages), available_lines)

        for msg in messages[-messages_to_show:]:
            if msg_y >= max_y:
                break
            if small_font.size(msg)[0] > max_text_width:
                words = msg.split(' ')
                current_line = ""
                for word in words:
                    test = current_line + (" " if current_line else "") + word
                    if small_font.size(test)[0] <= max_text_width:
                        current_line = test
                    else:
                        if current_line:
                            text = small_font.render(current_line, True, Colors.TEXT_MUTED)
                            surface.blit(text, (panel_x + 8, msg_y))
                            msg_y += 16
                        current_line = word
                if current_line and msg_y < max_y:
                    text = small_font.render(current_line, True, Colors.TEXT_MUTED)
                    surface.blit(text, (panel_x + 8, msg_y))
                    msg_y += 16
            else:
                text = small_font.render(msg, True, Colors.TEXT_MUTED)
                surface.blit(text, (panel_x + 8, msg_y))
                msg_y += 16

    def _render_tickets(self, surface, tickets, own_state, game_state):
        pygame = self._pygame
        Colors = self._Colors
        font = self._assets.get_font("small")
        header_font = self._assets.get_font("default")
        panel_x = 5
        panel_width = self.LEFT_PANEL_WIDTH - 10
        panel_y = self.WINDOW_HEIGHT - 160
        panel_height = 150

        pygame.draw.rect(surface, Colors.PANEL_BG,
                         (panel_x, panel_y, panel_width, panel_height), border_radius=8)
        pygame.draw.rect(surface, Colors.BORDER,
                         (panel_x, panel_y, panel_width, panel_height), 1, border_radius=8)

        header = header_font.render("Tickets", True, Colors.TEXT_DARK)
        surface.blit(header, (panel_x + 8, panel_y + 5))

        y = panel_y + 26
        max_y = panel_y + panel_height - 5
        max_text_width = panel_width - 16

        for ticket in tickets:
            if y >= max_y:
                break
            text_str = ticket.text if isinstance(ticket.text, str) else str(ticket)
            color = Colors.TEXT_DARK
            try:
                if own_state and hasattr(own_state, 'connectivity'):
                    connectivity = own_state.connectivity()
                    if connectivity and hasattr(connectivity, 'connected'):
                        pts = ticket.points(connectivity)
                        color = Colors.INFO_POSITIVE if pts > 0 else Colors.INFO_NEGATIVE
            except Exception:
                pass

            if font.size(text_str)[0] > max_text_width:
                words = text_str.split(' ')
                line1, line2 = "", ""
                for word in words:
                    test = line1 + (" " if line1 else "") + word
                    if font.size(test)[0] <= max_text_width:
                        line1 = test
                    else:
                        line2 += (" " if line2 else "") + word
                text1 = font.render(line1, True, color)
                surface.blit(text1, (panel_x + 8, y))
                y += 16
                if line2 and y < max_y:
                    text2 = font.render(line2.strip(), True, color)
                    surface.blit(text2, (panel_x + 12, y))
                    y += 16
            else:
                text = font.render(text_str, True, color)
                surface.blit(text, (panel_x + 8, y))
                y += 18


# ---------------------------------------------------------------------------
# MCP Game Player - bridges FastMCP tool calls to the game engine
# ---------------------------------------------------------------------------

class MCPGamePlayer(Player):
    """
    A Player implementation that waits for actions from FastMCP tool calls.

    The game engine runs in a background thread. When it needs a decision
    (next_turn, draw_slot, etc.) it puts a request in `_request_queue` and
    blocks on `_response_queue`. The FastMCP tools read the request, let the
    VLM decide, and put the answer back.
    """

    def __init__(self):
        self.own_id: Optional[PlayerId] = None
        self.player_names: Dict[PlayerId, str] = {}
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.tickets: List[Ticket] = []
        self.messages: List[str] = []
        self.game_over = False
        self.final_scores: Optional[Dict[PlayerId, int]] = None

        # Request/response queues for bridging game thread <-> MCP tools
        self._request_queue: queue.Queue = queue.Queue()
        self._response_queue: queue.Queue = queue.Queue()

        # Renderer
        self.renderer = HeadlessRenderer()

        # Track pending ticket options for choose_tickets
        self._pending_ticket_options: Optional[List[Ticket]] = None

    def _wait_for_response(self, request_type: str, data: Any = None) -> Any:
        """Post a request and block until a response arrives."""
        self._request_queue.put((request_type, data))
        return self._response_queue.get()

    def get_screenshot_png(self) -> bytes:
        """Render the current game state and return PNG bytes."""
        if not self.game_state or not self.own_state:
            # Return a placeholder if game hasn't started
            return b""
        return self.renderer.render(
            self.game_state, self.own_state, self.own_id,
            self.player_names, self.tickets, self.messages,
        )

    def get_state_dict(self) -> dict:
        """Return structured game state as a dict."""
        if not self.game_state or not self.own_state:
            return {"status": "waiting_for_game_start"}

        # Your cards
        cards = {}
        for card in self.own_state.cards():
            cards[card.name] = cards.get(card.name, 0) + 1

        # Face-up cards
        face_up = []
        for slot in constants.FACE_UP_CARD_SLOTS:
            c = self.game_state.card_state.face_up_card(slot)
            face_up.append({"slot": slot, "card": c.name})

        # Claimable routes
        claimable = []
        claimed_ids = {r.id for r in self.game_state.claimed_routes()}
        for route in ch_map.routes():
            if route.id not in claimed_ids and self.own_state.can_claim_route(route):
                options = self.own_state.possible_claim_cards(route)
                claimable.append({
                    "route_id": route.id,
                    "from": route.station1.name,
                    "to": route.station2.name,
                    "length": route.length,
                    "color": route.color.name if route.color else "NEUTRAL",
                    "is_tunnel": route.level.name == "UNDERGROUND",
                    "card_options": [
                        [c.name for c in opt] for opt in options[:3]
                    ],
                })

        # Your tickets
        ticket_info = []
        for t in self.tickets:
            text = t.text if isinstance(t.text, str) else str(t)
            completed = None
            try:
                if hasattr(self.own_state, 'connectivity'):
                    conn = self.own_state.connectivity()
                    pts = t.points(conn)
                    completed = pts > 0
            except Exception:
                pass
            ticket_info.append({"text": text, "completed": completed})

        # What the game is currently asking for
        pending = None
        try:
            req_type, req_data = self._request_queue.get_nowait()
            self._request_queue.put((req_type, req_data))  # put it back
            pending = req_type
        except queue.Empty:
            pass

        # Opponent info
        opp_id = PlayerId.PLAYER_2 if self.own_id == PlayerId.PLAYER_1 else PlayerId.PLAYER_1
        opp = self.game_state.player_state(opp_id)

        return {
            "your_cards": cards,
            "your_tickets": ticket_info,
            "cars_remaining": self.own_state.car_count(),
            "score": self.own_state.claim_points(),
            "face_up_cards": face_up,
            "deck_size": self.game_state.card_state.deck_size,
            "tickets_in_deck": self.game_state.tickets_count,
            "claimable_routes": claimable,
            "can_draw_cards": self.game_state.can_draw_cards(),
            "can_draw_tickets": self.game_state.can_draw_tickets(),
            "opponent": {
                "cards": opp.card_count,
                "cars": opp.car_count(),
                "routes": len(opp.routes),
                "tickets": opp.ticket_count,
            },
            "pending_action": pending,
            "game_over": self.game_over,
            "messages": self.messages[-10:],
        }

    # --- Player protocol ---

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self.own_id = own_id
        self.player_names = player_names

    def receive_info(self, info: str) -> None:
        self.messages.append(info)
        if len(self.messages) > 200:
            self.messages = self.messages[-100:]

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self.game_state = new_state
        self.own_state = own_state

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        self._pending_ticket_options = list(tickets)

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        options = self._pending_ticket_options or []
        # Ask VLM to choose (must keep >= 3)
        indices = self._wait_for_response("choose_initial_tickets", {
            "tickets": [t.text if isinstance(t.text, str) else str(t) for t in options],
            "min_keep": 3,
        })
        if isinstance(indices, list) and len(indices) >= 3:
            kept = [options[i] for i in indices if 0 <= i < len(options)]
            if len(kept) >= 3:
                self.tickets.extend(kept)
                return SortedBag.from_iterable(kept)
        # Fallback: keep all
        self.tickets.extend(options)
        return SortedBag.from_iterable(options)

    def next_turn(self) -> TurnKind:
        action = self._wait_for_response("next_turn")
        if action == "DRAW_CARDS":
            return TurnKind.DRAW_CARDS
        elif action == "CLAIM_ROUTE":
            return TurnKind.CLAIM_ROUTE
        elif action == "DRAW_TICKETS":
            return TurnKind.DRAW_TICKETS
        return TurnKind.DRAW_CARDS

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        ticket_list = list(options)
        self._pending_ticket_options = ticket_list
        indices = self._wait_for_response("choose_tickets", {
            "tickets": [t.text if isinstance(t.text, str) else str(t) for t in ticket_list],
            "min_keep": 1,
        })
        if isinstance(indices, list) and len(indices) >= 1:
            kept = [ticket_list[i] for i in indices if 0 <= i < len(ticket_list)]
            if len(kept) >= 1:
                self.tickets.extend(kept)
                return SortedBag.from_iterable(kept)
        # Fallback: keep first
        self.tickets.append(ticket_list[0])
        return SortedBag.from_iterable([ticket_list[0]])

    def draw_slot(self) -> int:
        slot = self._wait_for_response("draw_slot")
        if isinstance(slot, int) and -1 <= slot <= 4:
            return slot
        return constants.DECK_SLOT

    def claimed_route(self) -> Route:
        route_id = self._wait_for_response("claimed_route")
        for route in ch_map.routes():
            if route.id == route_id:
                self._pending_route = route
                return route
        # Fallback: first claimable
        claimed_ids = {r.id for r in self.game_state.claimed_routes()}
        for route in ch_map.routes():
            if route.id not in claimed_ids and self.own_state.can_claim_route(route):
                self._pending_route = route
                return route
        raise ValueError(f"No valid route for id: {route_id}")

    def initial_claim_cards(self) -> SortedBag[Card]:
        route = getattr(self, '_pending_route', None)
        if not route:
            return SortedBag()
        options = self.own_state.possible_claim_cards(route)
        if not options:
            return SortedBag()
        # Use the option with fewest locomotives (auto-pick for simplicity)
        options.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
        return options[0]

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        if not options:
            return SortedBag()
        # Ask VLM whether to pay extra for tunnel
        option_strs = [str(opt) for opt in options]
        answer = self._wait_for_response("choose_additional_cards", {
            "options": option_strs,
            "description": "Choose additional cards for tunnel claim, or 'abandon' to give up.",
        })
        if answer == "abandon" or answer is None:
            return SortedBag()
        if isinstance(answer, int) and 0 <= answer < len(options):
            return options[answer]
        # Default: pay with fewest locos
        options.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
        return options[0]


# ---------------------------------------------------------------------------
# Heuristic AI opponent (same as gui/main.py RandomAIPlayer)
# ---------------------------------------------------------------------------

class HeuristicOpponent(Player):
    """Simple AI that makes reasonable random moves."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.own_id: Optional[PlayerId] = None
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets_bag: Optional[SortedBag[Ticket]] = None
        self._last_route: Optional[Route] = None

    def init_players(self, own_id, player_names): self.own_id = own_id
    def receive_info(self, info): pass
    def update_state(self, new_state, own_state):
        self.game_state = new_state
        self.own_state = own_state
    def set_initial_ticket_choice(self, tickets):
        self.initial_tickets_bag = tickets

    def choose_initial_tickets(self):
        tickets = list(self.initial_tickets_bag)
        keep = self.rng.randint(3, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep])

    def next_turn(self):
        opts = []
        if self.game_state.can_draw_cards():
            opts.append(TurnKind.DRAW_CARDS)
        if self.game_state.can_draw_tickets():
            opts.append(TurnKind.DRAW_TICKETS)
        claimable = self._claimable()
        if claimable:
            opts.append(TurnKind.CLAIM_ROUTE)
        return self.rng.choice(opts) if opts else TurnKind.DRAW_CARDS

    def _claimable(self):
        if not self.own_state: return []
        claimed = {r.id for r in self.game_state.claimed_routes()}
        return [r for r in ch_map.routes()
                if r.id not in claimed and self.own_state.can_claim_route(r)]

    def choose_tickets(self, options):
        t = list(options)
        k = self.rng.randint(1, len(t))
        self.rng.shuffle(t)
        return SortedBag.from_iterable(t[:k])

    def draw_slot(self):
        return self.rng.choice([constants.DECK_SLOT] + constants.FACE_UP_CARD_SLOTS)

    def claimed_route(self):
        r = self.rng.choice(self._claimable())
        self._last_route = r
        return r

    def initial_claim_cards(self):
        if not self._last_route: return SortedBag()
        opts = self.own_state.possible_claim_cards(self._last_route)
        return self.rng.choice(opts) if opts else SortedBag()

    def choose_additional_cards(self, options):
        if self.rng.random() < 0.5: return SortedBag()
        return self.rng.choice(options) if options else SortedBag()


# ---------------------------------------------------------------------------
# MLP Opponent - trained RL agent as opponent
# ---------------------------------------------------------------------------

class MLPOpponent:
    """Use a trained MLP policy as opponent. Wraps RLPlayer."""

    def __init__(self, checkpoint_path: str):
        import torch
        from tchu.ai.rl.model import PolicyValueNet
        from tchu.ai.rl.rl_player import RLPlayer

        model = PolicyValueNet()
        ckpt = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        self._rl_player = RLPlayer(
            model, "cpu", deterministic=True, collect_trajectory=False,
        )

    # Delegate all Player protocol methods to the inner RLPlayer
    def init_players(self, own_id, player_names):
        self._rl_player.init_players(own_id, player_names)
    def receive_info(self, info):
        self._rl_player.receive_info(info)
    def update_state(self, new_state, own_state):
        self._rl_player.update_state(new_state, own_state)
    def set_initial_ticket_choice(self, tickets):
        self._rl_player.set_initial_ticket_choice(tickets)
    def choose_initial_tickets(self):
        return self._rl_player.choose_initial_tickets()
    def next_turn(self):
        return self._rl_player.next_turn()
    def draw_slot(self):
        return self._rl_player.draw_slot()
    def choose_tickets(self, options):
        return self._rl_player.choose_tickets(options)
    def claimed_route(self):
        return self._rl_player.claimed_route()
    def initial_claim_cards(self):
        return self._rl_player.initial_claim_cards()
    def choose_additional_cards(self, options):
        return self._rl_player.choose_additional_cards(options)


# ---------------------------------------------------------------------------
# Opponent factory
# ---------------------------------------------------------------------------

_opponent_config: Optional[str] = None  # "heuristic" or "mlp:<checkpoint_path>"


def _create_opponent(seed: int):
    """Create an opponent based on the global config."""
    if _opponent_config and _opponent_config.startswith("mlp:"):
        checkpoint_path = _opponent_config[4:]
        return MLPOpponent(checkpoint_path)
    # Default: heuristic
    return HeuristicOpponent(random.Random(seed))


# ---------------------------------------------------------------------------
# FastMCP Server
# ---------------------------------------------------------------------------

mcp = FastMCP(
    name="tchu-game",
    instructions="""You are playing tCHu, a Swiss Ticket to Ride board game.

GAME RULES:
- 2-player game on the Swiss railway map
- Score points by claiming routes and completing tickets
- 8 card colors + LOCOMOTIVE (wild). Draw 2 cards/turn or claim 1 route or draw tickets
- Route points: length 1=1pt, 2=2pt, 3=4pt, 4=7pt, 5=10pt, 6=15pt
- Tunnels may require extra cards
- Game ends when a player has <=2 cars left; longest trail bonus = +10 pts

WORKFLOW - Always follow this loop:
1. Call get_screenshot to SEE the game board
2. Call get_game_state to get structured data about your cards, routes, etc.
3. Decide your action based on what you see and the data
4. Call the appropriate action tool (draw_card, claim_route, draw_tickets)
5. Repeat from step 1

STRATEGY TIPS:
- Complete tickets for bonus points (failed tickets LOSE points!)
- Longer routes give more points per car
- Locomotives are wild - save them for tunnels
- Watch opponent car count - plan your endgame
""",
)

# Global game state - set when game starts
_player: Optional[MCPGamePlayer] = None
_game_thread: Optional[threading.Thread] = None


def _get_player() -> MCPGamePlayer:
    """Get the active game player, starting a game if needed."""
    global _player, _game_thread
    if _player is None:
        _player = MCPGamePlayer()
        _start_game(_player)
    return _player


def _start_game(player: MCPGamePlayer, seed: int = 42):
    """Start a game in a background thread."""
    global _game_thread

    rng = random.Random(seed)
    opponent = _create_opponent(rng.randint(0, 10000))

    players = {
        PlayerId.PLAYER_1: player,
        PlayerId.PLAYER_2: opponent,
    }
    player_names = {
        PlayerId.PLAYER_1: "VLM Agent",
        PlayerId.PLAYER_2: "Heuristic AI",
    }
    tickets = SortedBag.from_iterable(ch_map.tickets())

    def run_game():
        try:
            scores = Game.play(players, player_names, tickets, rng)
            player.game_over = True
            player.final_scores = scores
            player.messages.append(
                f"Game Over! VLM Agent: {scores[PlayerId.PLAYER_1]} pts, "
                f"Heuristic AI: {scores[PlayerId.PLAYER_2]} pts"
            )
        except Exception as e:
            player.game_over = True
            player.messages.append(f"Game error: {e}")

    _game_thread = threading.Thread(target=run_game, daemon=True)
    _game_thread.start()


# -- Tools --

@mcp.tool
def get_screenshot() -> Image:
    """Get a screenshot of the current game board showing the map, cards, routes and player info.

    Call this to SEE the game visually - the image shows:
    - The Swiss railway map with claimed routes colored by player
    - Face-up cards available to draw (right side)
    - Your hand of cards (bottom)
    - Player stats and messages (left panel)
    - Your tickets (bottom-left)
    """
    player = _get_player()
    png_bytes = player.get_screenshot_png()
    if not png_bytes:
        return Image(data=b"", format="png")
    return Image(data=png_bytes, format="png")


@mcp.tool
def get_game_state() -> str:
    """Get the structured game state as JSON.

    Returns your cards, tickets, claimable routes, face-up cards,
    opponent info, and what action the game is waiting for.
    """
    player = _get_player()
    return json.dumps(player.get_state_dict(), indent=2)


@mcp.tool
def draw_card(slot: int) -> str:
    """Draw a card from the face-up cards or deck.

    Args:
        slot: Which card to draw.
              -1 = draw from deck (blind)
              0-4 = draw the face-up card at that slot position

    Note: If you draw a face-up LOCOMOTIVE, you can only draw 1 card that turn.
    The game will ask you to draw again for your second card.
    """
    player = _get_player()
    if slot < -1 or slot > 4:
        return json.dumps({"error": "slot must be -1 (deck) or 0-4 (face-up)"})

    # Check what the game is currently requesting
    try:
        req_type, req_data = player._request_queue.get(timeout=5)
    except queue.Empty:
        return json.dumps({"error": "Game is not waiting for an action. Check get_game_state."})

    if req_type == "next_turn":
        # VLM chose to draw cards
        player._response_queue.put("DRAW_CARDS")
        # Now game will ask for draw_slot
        req_type2, _ = player._request_queue.get(timeout=10)
        if req_type2 == "draw_slot":
            player._response_queue.put(slot)
            # Check if game asks for second draw
            try:
                req_type3, _ = player._request_queue.get(timeout=5)
                if req_type3 == "draw_slot":
                    # Put the request back - VLM needs to call draw_card again
                    player._request_queue.put((req_type3, None))
                    return json.dumps({
                        "status": "ok",
                        "message": f"Drew card from {'deck' if slot == -1 else f'slot {slot}'}. "
                                   "Call draw_card again for your second card.",
                        "need_second_draw": True,
                    })
                else:
                    # Turn is over, put back whatever came next
                    player._request_queue.put((req_type3, None))
                    return json.dumps({
                        "status": "ok",
                        "message": f"Drew card from {'deck' if slot == -1 else f'slot {slot}'}. Turn complete.",
                        "need_second_draw": False,
                    })
            except queue.Empty:
                return json.dumps({"status": "ok", "message": "Card drawn. Turn complete."})
        else:
            player._request_queue.put((req_type2, req_data))
            return json.dumps({"error": f"Unexpected game request: {req_type2}"})

    elif req_type == "draw_slot":
        # Game already asked for a draw slot (second card of the turn)
        player._response_queue.put(slot)
        return json.dumps({
            "status": "ok",
            "message": f"Drew second card from {'deck' if slot == -1 else f'slot {slot}'}. Turn complete.",
        })

    else:
        # Put the request back
        player._request_queue.put((req_type, req_data))
        return json.dumps({"error": f"Game is waiting for '{req_type}', not a card draw."})


@mcp.tool
def claim_route(route_id: str) -> str:
    """Claim a route on the map using cards from your hand.

    Args:
        route_id: The route ID to claim (e.g. 'BER_LUC_1').
                  Use get_game_state to see claimable routes and their IDs.

    Cards are automatically selected (fewest locomotives used).
    For tunnels, the game may ask for additional cards.
    """
    player = _get_player()

    # Validate route exists and is claimable
    valid_route = None
    for r in ch_map.routes():
        if r.id == route_id:
            valid_route = r
            break
    if not valid_route:
        return json.dumps({"error": f"Unknown route_id: {route_id}"})

    try:
        req_type, req_data = player._request_queue.get(timeout=5)
    except queue.Empty:
        return json.dumps({"error": "Game is not waiting for an action."})

    if req_type == "next_turn":
        player._response_queue.put("CLAIM_ROUTE")
        # Game asks for which route
        req2, _ = player._request_queue.get(timeout=10)
        if req2 == "claimed_route":
            player._response_queue.put(route_id)
            # Game handles initial_claim_cards automatically
            # Check if tunnel asks for additional cards
            try:
                req3, req3_data = player._request_queue.get(timeout=5)
                if req3 == "choose_additional_cards":
                    # Put back for the VLM to decide via choose_tunnel_cards
                    player._request_queue.put((req3, req3_data))
                    return json.dumps({
                        "status": "tunnel",
                        "message": f"Attempting tunnel route {route_id}. Extra cards needed! "
                                   "Call choose_tunnel_cards to pay or abandon.",
                        "options": req3_data.get("options", []) if isinstance(req3_data, dict) else [],
                    })
                else:
                    player._request_queue.put((req3, req3_data))
                    return json.dumps({
                        "status": "ok",
                        "message": f"Successfully claimed route {route_id}!",
                    })
            except queue.Empty:
                return json.dumps({"status": "ok", "message": f"Claimed route {route_id}!"})
        else:
            player._request_queue.put((req2, req_data))
            return json.dumps({"error": f"Unexpected: {req2}"})
    else:
        player._request_queue.put((req_type, req_data))
        return json.dumps({"error": f"Game is waiting for '{req_type}', not a route claim."})


@mcp.tool
def draw_tickets() -> str:
    """Draw new destination tickets.

    You'll draw 3 tickets and must keep at least 1.
    After calling this, use choose_tickets to pick which ones to keep.
    """
    player = _get_player()

    try:
        req_type, req_data = player._request_queue.get(timeout=5)
    except queue.Empty:
        return json.dumps({"error": "Game is not waiting for an action."})

    if req_type == "next_turn":
        player._response_queue.put("DRAW_TICKETS")
        # Game will call choose_tickets -> our Player posts to request_queue
        req2, req2_data = player._request_queue.get(timeout=10)
        if req2 in ("choose_tickets", "choose_initial_tickets"):
            player._request_queue.put((req2, req2_data))
            return json.dumps({
                "status": "ok",
                "message": "Tickets drawn! Call choose_tickets to select which to keep.",
                "tickets": req2_data.get("tickets", []) if isinstance(req2_data, dict) else [],
                "min_keep": req2_data.get("min_keep", 1) if isinstance(req2_data, dict) else 1,
            })
        else:
            player._request_queue.put((req2, req2_data))
            return json.dumps({"error": f"Unexpected: {req2}"})
    else:
        player._request_queue.put((req_type, req_data))
        return json.dumps({"error": f"Game is waiting for '{req_type}', not ticket draw."})


@mcp.tool
def choose_tickets(ticket_indices: list[int]) -> str:
    """Choose which tickets to keep after drawing.

    Args:
        ticket_indices: List of ticket indices to keep (0-indexed).
                       Must keep at least 1 (or 3 for initial selection).

    Example: choose_tickets([0, 2]) keeps the 1st and 3rd tickets.
    """
    player = _get_player()

    try:
        req_type, req_data = player._request_queue.get(timeout=5)
    except queue.Empty:
        return json.dumps({"error": "Game is not waiting for ticket selection."})

    if req_type in ("choose_tickets", "choose_initial_tickets"):
        min_keep = req_data.get("min_keep", 1) if isinstance(req_data, dict) else 1
        if len(ticket_indices) < min_keep:
            player._request_queue.put((req_type, req_data))
            return json.dumps({
                "error": f"Must keep at least {min_keep} ticket(s). "
                         f"You selected {len(ticket_indices)}."
            })
        player._response_queue.put(ticket_indices)
        return json.dumps({
            "status": "ok",
            "message": f"Kept {len(ticket_indices)} ticket(s).",
        })
    else:
        player._request_queue.put((req_type, req_data))
        return json.dumps({"error": f"Game is waiting for '{req_type}', not ticket selection."})


@mcp.tool
def choose_tunnel_cards(option_index: int = 0, abandon: bool = False) -> str:
    """Choose additional cards for a tunnel claim, or abandon.

    Args:
        option_index: Index of the card option to use (0 = fewest locomotives).
        abandon: Set to True to give up the tunnel claim.
    """
    player = _get_player()

    try:
        req_type, req_data = player._request_queue.get(timeout=5)
    except queue.Empty:
        return json.dumps({"error": "Game is not waiting for tunnel card selection."})

    if req_type == "choose_additional_cards":
        if abandon:
            player._response_queue.put("abandon")
            return json.dumps({"status": "ok", "message": "Tunnel claim abandoned."})
        player._response_queue.put(option_index)
        return json.dumps({"status": "ok", "message": f"Paid additional cards (option {option_index})."})
    else:
        player._request_queue.put((req_type, req_data))
        return json.dumps({"error": f"Game is waiting for '{req_type}', not tunnel cards."})


@mcp.tool
def new_game(seed: int = 42) -> str:
    """Start a new game (resets everything).

    Args:
        seed: Random seed for reproducibility.
    """
    global _player, _game_thread
    _player = MCPGamePlayer()
    _start_game(_player, seed)
    return json.dumps({
        "status": "ok",
        "message": f"New game started (seed={seed}). You are 'VLM Agent' (Player 1). "
                   "Call get_screenshot and get_game_state to begin.",
    })


# -- Entry point --

if __name__ == "__main__":
    import sys
    for arg in sys.argv[1:]:
        if arg.startswith("--opponent="):
            _opponent_config = arg.split("=", 1)[1]
            print(f"Opponent: {_opponent_config}")
    mcp.run()
