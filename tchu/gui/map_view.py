"""Map view component for displaying the game map."""

from __future__ import annotations
from typing import Optional, List, Tuple, Callable
import math
import pygame

from .colors import Colors
from .assets import Assets
from .route_data import ROUTE_SEGMENTS, SEGMENT_WIDTH, SEGMENT_HEIGHT, get_route_key_from_id
from ..game.route import Route, Level
from ..game.player_id import PlayerId
from ..game import ch_map


class MapView:
    """
    Renders the game map and claimed routes.

    The map shows:
    - Background map image
    - Available routes (greyed out)
    - Claimed routes (colored by player)
    - Selection highlighting
    """

    # Default map dimensions (original map.png is 1120x730)
    DEFAULT_MAP_WIDTH = 1120
    DEFAULT_MAP_HEIGHT = 730

    def __init__(self, x: int = 0, y: int = 0, scale: float = 1.0):
        """
        Initialize the map view.

        Args:
            x: X position on screen
            y: Y position on screen
            scale: Scale factor for the map (1.0 = original size)
        """
        self.x = x
        self.y = y
        self.scale = scale
        self._assets = Assets.get()
        self._claimed_routes: dict[Route, PlayerId] = {}
        self._blocked_route_ids: set[str] = set()  # double-route blocked IDs
        self._selected_route: Optional[Route] = None
        self._on_route_click: Optional[Callable[[Route], None]] = None
        self._surface: Optional[pygame.Surface] = None

    def set_claimed_routes(self, claimed: dict[Route, PlayerId]) -> None:
        """Update the set of claimed routes."""
        self._claimed_routes = claimed
        # Compute double-route blocked IDs (2-player rule)
        self._blocked_route_ids = set()
        claimed_routes = list(claimed.keys())
        all_routes = ch_map.routes()
        for route in all_routes:
            if route in claimed:
                continue
            for cr in claimed_routes:
                if ((cr.station1 == route.station1 and cr.station2 == route.station2) or
                        (cr.station1 == route.station2 and cr.station2 == route.station1)):
                    self._blocked_route_ids.add(route.id)
                    break

    def set_selected_route(self, route: Optional[Route]) -> None:
        """Set the currently selected route."""
        self._selected_route = route

    def set_on_route_click(self, callback: Callable[[Route], None]) -> None:
        """Set callback for when a route is clicked."""
        self._on_route_click = callback

    def get_surface(self) -> Optional[pygame.Surface]:
        """Get the rendered map surface."""
        return self._surface

    @property
    def width(self) -> int:
        """Get the map width."""
        if self._assets.map_image:
            return int(self._assets.map_image.get_width() * self.scale)
        return int(self.DEFAULT_MAP_WIDTH * self.scale)

    @property
    def height(self) -> int:
        """Get the map height."""
        if self._assets.map_image:
            return int(self._assets.map_image.get_height() * self.scale)
        return int(self.DEFAULT_MAP_HEIGHT * self.scale)

    def render(self) -> pygame.Surface:
        """Render the map and return the surface."""
        # Create surface
        self._surface = pygame.Surface((self.width, self.height))
        self._surface.fill(Colors.BACKGROUND)

        # Draw map background
        map_img = self._assets.map_image
        if map_img:
            if self.scale != 1.0:
                scaled = pygame.transform.scale(map_img, (self.width, self.height))
                self._surface.blit(scaled, (0, 0))
            else:
                self._surface.blit(map_img, (0, 0))

        # Draw all route segments
        self._draw_all_routes()

        return self._surface

    def _draw_all_routes(self) -> None:
        """Draw all route segments on the map."""
        all_routes = ch_map.routes()

        for route in all_routes:
            # Check if claimed
            owner = self._claimed_routes.get(route)
            blocked = route.id in self._blocked_route_ids

            # Get route segment key from route ID (e.g., "BEL_LUG_1")
            route_key = get_route_key_from_id(route.id)

            if route_key and route_key in ROUTE_SEGMENTS:
                segments = ROUTE_SEGMENTS[route_key]
                self._draw_route_segments(route, segments, owner, blocked)

    def _draw_route_segments(self, route: Route, segments: List[Tuple[int, int, int]],
                             owner: Optional[PlayerId], blocked: bool = False) -> None:
        """Draw segments for a single route."""
        for x, y, rotation in segments:
            # CSS translate-x/y is the top-left of the 36x12 rect.
            # JavaFX rotates around the center, so the true center is (x+18, y+6).
            cx = (x + SEGMENT_WIDTH / 2) * self.scale
            cy = (y + SEGMENT_HEIGHT / 2) * self.scale
            sx = int(cx)
            sy = int(cy)
            sw = int(SEGMENT_WIDTH * self.scale)
            sh = int(SEGMENT_HEIGHT * self.scale)

            # Create segment surface
            segment_surf = pygame.Surface((sw, sh), pygame.SRCALPHA)

            if blocked and not owner:
                # Double-route blocked: draw dimmed with X
                pygame.draw.rect(segment_surf, (80, 80, 80, 120), (0, 0, sw, sh), border_radius=3)
                pygame.draw.line(segment_surf, (200, 60, 60, 180), (2, 2), (sw - 2, sh - 2), 2)
                pygame.draw.line(segment_surf, (200, 60, 60, 180), (sw - 2, 2), (2, sh - 2), 2)
            elif owner:
                # Claimed - fill with player color
                player_color = Colors.for_player(owner.value)
                pygame.draw.rect(segment_surf, player_color, (0, 0, sw, sh), border_radius=3)
                pygame.draw.rect(segment_surf, (255, 255, 255), (0, 0, sw, sh), 1, border_radius=3)

                # Draw wagon wheels (circles)
                wheel_radius = max(2, int(3 * self.scale))
                wheel_y = sh // 2
                pygame.draw.circle(segment_surf, (255, 255, 255), (sw // 4, wheel_y), wheel_radius)
                pygame.draw.circle(segment_surf, (255, 255, 255), (3 * sw // 4, wheel_y), wheel_radius)
                pygame.draw.circle(segment_surf, (100, 100, 100), (sw // 4, wheel_y), wheel_radius, 1)
                pygame.draw.circle(segment_surf, (100, 100, 100), (3 * sw // 4, wheel_y), wheel_radius, 1)
            else:
                # Unclaimed route
                if route.color:
                    route_color = Colors.for_route_color(route.color.name)
                else:
                    route_color = (180, 180, 180)  # Neutral gray

                # Darker border color
                border_color = tuple(max(0, c - 80) for c in route_color)

                if route.level == Level.UNDERGROUND:
                    # TUNNEL: dashed borders, slightly darker fill
                    tunnel_fill = tuple(max(0, c - 30) for c in route_color)
                    pygame.draw.rect(segment_surf, tunnel_fill, (0, 0, sw, sh), border_radius=3)

                    # Dashed border all around
                    dash_len = max(4, int(5 * self.scale))
                    gap_len = max(3, int(4 * self.scale))
                    border_width = 2

                    # Top border dashes
                    x_pos = 0
                    while x_pos < sw:
                        end_x = min(x_pos + dash_len, sw)
                        pygame.draw.line(segment_surf, border_color, (x_pos, 1), (end_x, 1), border_width)
                        x_pos += dash_len + gap_len

                    # Bottom border dashes
                    x_pos = 0
                    while x_pos < sw:
                        end_x = min(x_pos + dash_len, sw)
                        pygame.draw.line(segment_surf, border_color, (x_pos, sh - 2), (end_x, sh - 2), border_width)
                        x_pos += dash_len + gap_len

                    # Left and right dashed borders
                    y_pos = 0
                    while y_pos < sh:
                        end_y = min(y_pos + dash_len, sh)
                        pygame.draw.line(segment_surf, border_color, (1, y_pos), (1, end_y), border_width)
                        pygame.draw.line(segment_surf, border_color, (sw - 2, y_pos), (sw - 2, end_y), border_width)
                        y_pos += dash_len + gap_len
                else:
                    # OVERGROUND: solid borders, lighter fill
                    pygame.draw.rect(segment_surf, route_color, (0, 0, sw, sh), border_radius=3)
                    pygame.draw.rect(segment_surf, border_color, (0, 0, sw, sh), 2, border_radius=3)

            # Rotate and blit
            rotated = pygame.transform.rotate(segment_surf, -rotation)
            rect = rotated.get_rect(center=(sx, sy))
            self._surface.blit(rotated, rect)

    # Station positions computed from route segment endpoints.
    # For each station code, average the nearest segment positions from all
    # routes touching that station.  Computed once at class level.
    _STATION_POSITIONS: Optional[dict] = None

    @classmethod
    def _compute_station_positions(cls) -> dict:
        """Compute station (x,y) from route segment data."""
        if cls._STATION_POSITIONS is not None:
            return cls._STATION_POSITIONS

        from .route_data import ROUTE_SEGMENTS
        # Accumulate (x, y) samples per station code
        samples: dict = {}  # code -> list of (x, y)
        for key, segments in ROUTE_SEGMENTS.items():
            parts = key.rsplit("_", 1)  # e.g. "BAD_BAL" and "1"
            station_part = parts[0]  # "BAD_BAL"
            codes = station_part.split("_")  # ["BAD", "BAL"]
            if len(codes) < 2 or not segments:
                continue
            code1, code2 = codes[0], codes[1]
            # First segment is near station1, last near station2
            # CSS coords are top-left; offset to center
            s1x = segments[0][0] + SEGMENT_WIDTH / 2
            s1y = segments[0][1] + SEGMENT_HEIGHT / 2
            s2x = segments[-1][0] + SEGMENT_WIDTH / 2
            s2y = segments[-1][1] + SEGMENT_HEIGHT / 2
            samples.setdefault(code1, []).append((s1x, s1y))
            samples.setdefault(code2, []).append((s2x, s2y))

        positions = {}
        for code, pts in samples.items():
            avg_x = sum(p[0] for p in pts) / len(pts)
            avg_y = sum(p[1] for p in pts) / len(pts)
            positions[code] = (avg_x, avg_y)

        cls._STATION_POSITIONS = positions
        return positions

    def _draw_station_dots(self) -> None:
        """Draw small circles at each station position."""
        if not self._surface:
            return
        positions = self._compute_station_positions()
        radius = max(3, int(4 * self.scale))
        for code, (x, y) in positions.items():
            sx = int(x * self.scale)
            sy = int(y * self.scale)
            # White fill with dark border
            pygame.draw.circle(self._surface, (255, 255, 255), (sx, sy), radius + 1)
            pygame.draw.circle(self._surface, (60, 60, 60), (sx, sy), radius + 1, 1)
            pygame.draw.circle(self._surface, (80, 80, 80), (sx, sy), radius)

    def _get_route_center(self, route: Route) -> Optional[Tuple[int, int]]:
        """
        Get the approximate center position of a route.

        Uses actual route segment positions when available.
        """
        # First try to get center from actual route segment data
        segments = ROUTE_SEGMENTS.get(route.id)
        if segments:
            # CSS coords are top-left; true center offset by half segment
            avg_x = sum(s[0] + SEGMENT_WIDTH / 2 for s in segments) / len(segments)
            avg_y = sum(s[1] + SEGMENT_HEIGHT / 2 for s in segments) / len(segments)
            return (int(avg_x * self.scale), int(avg_y * self.scale))

        # Fallback: Station name to approximate position mapping
        # These are rough positions for the Swiss map
        station_positions = {
            "Baden": (520, 140),
            "Bâle": (380, 110),
            "Bellinzone": (710, 600),
            "Berne": (340, 330),
            "Brigue": (480, 530),
            "Brugg": (960, 560),
            "Coire": (840, 380),
            "Davos": (950, 380),
            "Delémont": (290, 175),
            "Fribourg": (285, 380),
            "Genève": (30, 580),
            "Interlaken": (440, 430),
            "Kreuzlingen": (760, 80),
            "La Chaux-de-Fonds": (170, 265),
            "Lausanne": (170, 470),
            "Locarno": (660, 600),
            "Lucerne": (545, 310),
            "Lugano": (740, 660),
            "Martigny": (240, 630),
            "Neuchâtel": (220, 310),
            "Olten": (430, 195),
            "Pfäffikon": (665, 260),
            "Saint-Gall": (790, 155),
            "Sargans": (810, 310),
            "Schaffhouse": (600, 65),
            "Schwyz": (615, 320),
            "Sion": (340, 565),
            "Soleure": (360, 225),
            "Vaduz": (860, 265),
            "Wassen": (640, 430),
            "Winterthour": (650, 125),
            "Yverdon": (150, 390),
            "Zoug": (590, 265),
            "Zürich": (595, 175),
            # Foreign countries
            "Allemagne": (380, 65),
            "Autriche": (980, 260),
            "France": (70, 240),
            "Italie": (780, 680),
        }

        # Get station positions
        s1_name = route.station1.name
        s2_name = route.station2.name

        p1 = station_positions.get(s1_name)
        p2 = station_positions.get(s2_name)

        if p1 and p2:
            # Return midpoint
            return (
                int((p1[0] + p2[0]) / 2 * self.scale),
                int((p1[1] + p2[1]) / 2 * self.scale),
            )

        return None

    def _point_in_rotated_rect(self, px: float, py: float,
                                 cx: float, cy: float,
                                 width: float, height: float,
                                 rotation_deg: float) -> bool:
        """
        Check if point (px, py) is inside a rotated rectangle.

        Args:
            px, py: Point coordinates
            cx, cy: Rectangle center
            width, height: Rectangle dimensions
            rotation_deg: Rotation in degrees
        """
        # Translate point to rectangle's local coordinate system
        dx = px - cx
        dy = py - cy

        # Rotate point by -rotation to align with rectangle axes
        angle_rad = math.radians(-rotation_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        # Rotated point in local coordinates
        local_x = dx * cos_a - dy * sin_a
        local_y = dx * sin_a + dy * cos_a

        # Check if inside rectangle bounds (with small padding for easier clicking)
        padding = 2
        half_w = width / 2 + padding
        half_h = height / 2 + padding

        return -half_w <= local_x <= half_w and -half_h <= local_y <= half_h

    def handle_click(self, screen_x: int, screen_y: int) -> Optional[Route]:
        """
        Handle a mouse click on the map.

        Returns the clicked route if any, None otherwise.
        Uses precise rectangle hit detection on route segments.
        """
        # Convert to map coordinates
        map_x = screen_x - self.x
        map_y = screen_y - self.y

        if not (0 <= map_x < self.width and 0 <= map_y < self.height):
            return None

        all_routes = ch_map.routes()
        claimed_ids = {r.id for r in self._claimed_routes}

        # Scaled segment dimensions
        seg_width = SEGMENT_WIDTH * self.scale
        seg_height = SEGMENT_HEIGHT * self.scale

        for route in all_routes:
            if route.id in claimed_ids:
                continue  # Skip claimed routes
            if route.id in self._blocked_route_ids:
                continue  # Skip double-route blocked

            # Get route segments
            route_key = get_route_key_from_id(route.id)
            if route_key and route_key in ROUTE_SEGMENTS:
                segments = ROUTE_SEGMENTS[route_key]

                # Check each segment rectangle
                for seg_x, seg_y, rotation in segments:
                    # CSS coords are top-left; center is offset by half segment size
                    cx = (seg_x + SEGMENT_WIDTH / 2) * self.scale
                    cy = (seg_y + SEGMENT_HEIGHT / 2) * self.scale

                    if self._point_in_rotated_rect(map_x, map_y, cx, cy,
                                                    seg_width, seg_height, rotation):
                        if self._on_route_click:
                            self._on_route_click(route)
                        return route

        return None
