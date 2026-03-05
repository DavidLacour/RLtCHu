"""Strategic heuristic player for tCHu targeting 90+ avg score.

Key strategies:
- MST-based synergy ticket selection
- Dijkstra-based route planning toward ticket completion
- Smart card drawing targeting needed colors
- Endgame awareness (stop pursuing hopeless tickets)
"""

from typing import Dict, List, Optional, Set, Tuple

from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.card import Card, CARS
from tchu.game.route import Route, Level
from tchu.game.sorted_bag import SortedBag
from tchu.game.station_partition import StationPartitionBuilder
from tchu.game import ch_map, constants

from tchu.ai.rl.state_encoder import (
    ALL_ROUTES, ROUTE_TO_IDX, ALL_PAIRS_DIST,
    best_ticket_combo,
    _build_available_adj, _best_trip_progress,
)

NUM_ROUTES = len(ALL_ROUTES)


class StrategicPlayer(Player):
    """Ticket-completion-focused heuristic player."""

    def __init__(self):
        self.own_id: Optional[PlayerId] = None
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets: Optional[SortedBag] = None
        self._cached_route: Optional[Route] = None
        # Recomputed each update_state
        self._target_routes: Dict[int, float] = {}  # route_idx -> relevance score
        self._connectivity = None
        self._my_route_ids: Set[str] = set()
        self._opp_route_ids: Set[str] = set()
        self._ticket_info: List[Tuple] = []  # (is_done, progress, remaining, path_routes, tval, ticket)
        self._needed_colors: Dict[Card, int] = {}  # card -> count needed
        self._my_stations: Set[int] = set()  # stations I connect to
        self._draw_count = 0  # track which draw call we're on
        self._failed_routes: Set[str] = set()  # tunnel routes that failed
        self._prev_route_count = 0  # detect failed claims

    # ── Initialization ──────────────────────────────────────────────

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self.own_id = own_id

    def receive_info(self, info: str) -> None:
        pass

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self.game_state = new_state
        self.own_state = own_state
        self._draw_count = 0
        # Detect failed tunnel claims
        new_count = len(own_state.routes)
        if new_count != self._prev_route_count:
            self._failed_routes.clear()
        elif self._cached_route and self._cached_route.level == Level.UNDERGROUND:
            self._failed_routes.add(self._cached_route.id)
        self._prev_route_count = new_count
        self._cached_route = None
        self._recompute_plan()

    def set_initial_ticket_choice(self, tickets: SortedBag) -> None:
        self.initial_tickets = tickets

    # ── Ticket Selection ────────────────────────────────────────────

    def choose_initial_tickets(self) -> SortedBag:
        tickets = list(self.initial_tickets)
        # Score each ticket: points / distance (prefer high value easy tickets)
        scored = []
        for t in tickets:
            best_trip = max(t.trips, key=lambda tr: tr.points)
            dist = ALL_PAIRS_DIST.get(
                (best_trip.from_station.id, best_trip.to_station.id),
                ALL_PAIRS_DIST.get((best_trip.to_station.id, best_trip.from_station.id), 99))
            scored.append((best_trip.points / (dist + 1), t))
        scored.sort(key=lambda x: x[0], reverse=True)
        # Keep best 3 by value/distance ratio, but use MST synergy among top candidates
        top = [t for _, t in scored[:4]]  # Consider top 4
        chosen = best_ticket_combo(top, 3)
        return SortedBag.from_iterable(chosen)

    def choose_tickets(self, options: SortedBag) -> SortedBag:
        tickets = list(options)
        cars_left = self.own_state.car_count()

        # Build connectivity
        builder = StationPartitionBuilder(ch_map.STATION_COUNT)
        for r in self.own_state.routes:
            builder.connect(r.station1, r.station2)
        connectivity = builder.build()

        avail_adj = _build_available_adj(self._my_route_ids, self._opp_route_ids)

        scored = []
        for t in tickets:
            is_done, _, remaining, _, tval = _best_trip_progress(
                t, connectivity, avail_adj
            )
            if is_done:
                # Already completed — free points, always keep
                scored.append((1000 + tval, t))
            elif remaining <= 5 and remaining < float('inf'):
                # Very close — 1-2 more routes needed
                scored.append((tval / (remaining + 1), t))
            else:
                # Everything else — avoid (risk of failure)
                scored.append((-tval * 3, t))

        scored.sort(key=lambda x: x[0], reverse=True)

        # Keep all tickets with positive score, minimum 1
        keep = []
        for score, t in scored:
            if score > 0 or not keep:
                keep.append(t)
        return SortedBag.from_iterable(keep)

    # ── Route Planning (recomputed each state update) ───────────────

    def _recompute_plan(self):
        if not self.own_state or not self.game_state:
            return

        # Build connectivity
        builder = StationPartitionBuilder(ch_map.STATION_COUNT)
        for r in self.own_state.routes:
            builder.connect(r.station1, r.station2)
        self._connectivity = builder.build()

        self._my_route_ids = {r.id for r in self.own_state.routes}
        opp_pub = self.game_state.player_state(self.own_id.next())
        self._opp_route_ids = {r.id for r in opp_pub.routes}

        # Track my stations
        self._my_stations = set()
        for r in self.own_state.routes:
            self._my_stations.add(r.station1.id)
            self._my_stations.add(r.station2.id)

        avail_adj = _build_available_adj(self._my_route_ids, self._opp_route_ids)

        # Analyze each ticket
        self._ticket_info = []
        self._target_routes = {}
        self._needed_colors = {}

        tickets = self.own_state.tickets()
        if not tickets:
            return

        tickets_list = sorted(
            tickets,
            key=lambda t: max(trip.points for trip in t.trips),
            reverse=True,
        )

        cars_left = self.own_state.car_count()
        hand_counts = self._count_hand()

        for ticket in tickets_list:
            is_done, progress, remaining, path_routes, tval = _best_trip_progress(
                ticket, self._connectivity, avail_adj
            )
            self._ticket_info.append((is_done, progress, remaining, path_routes, tval, ticket))

            if is_done:
                continue

            # Skip hopeless tickets in endgame
            if remaining > cars_left or remaining == float('inf'):
                continue

            # Add routes on this ticket's path to target set
            for ridx in path_routes:
                route = ALL_ROUTES[ridx]
                if route.id not in self._my_route_ids:
                    self._target_routes[ridx] = self._target_routes.get(ridx, 0) + tval

            # Compute needed colors for these routes
            for ridx in path_routes:
                route = ALL_ROUTES[ridx]
                if route.id in self._my_route_ids:
                    continue
                if route.color is not None:
                    card = Card.of(route.color)
                    need = route.length - hand_counts.get(card, 0) - hand_counts.get(Card.LOCOMOTIVE, 0)
                    if need > 0:
                        self._needed_colors[card] = self._needed_colors.get(card, 0) + need
                else:
                    # Neutral: find best color we already have
                    best_card = max(CARS, key=lambda c: hand_counts.get(c, 0))
                    need = route.length - hand_counts.get(best_card, 0) - hand_counts.get(Card.LOCOMOTIVE, 0)
                    if need > 0:
                        self._needed_colors[best_card] = self._needed_colors.get(best_card, 0) + need

    def _count_hand(self) -> Dict[Card, int]:
        counts: Dict[Card, int] = {}
        for card in self.own_state.cards():
            counts[card] = counts.get(card, 0) + 1
        return counts

    # ── Claimable Routes ────────────────────────────────────────────

    def _get_claimable(self) -> List[Route]:
        if not self.own_state:
            return []
        claimed_ids = {r.id for r in self.game_state.claimed_routes()}
        hand_counts = self._count_hand()
        loco_count = hand_counts.get(Card.LOCOMOTIVE, 0)
        claimable = []
        for route in ALL_ROUTES:
            if route.id in claimed_ids:
                continue
            if route.id in self._failed_routes:
                continue
            if not self.own_state.can_claim_route(route):
                continue
            # For tunnels: require buffer for short tunnels, allow long tunnels with less buffer
            if route.level == Level.UNDERGROUND:
                if route.color is not None:
                    color_card = Card.of(route.color)
                    available_extra = hand_counts.get(color_card, 0) + loco_count - route.length
                else:
                    best_color_count = max((hand_counts.get(c, 0) for c in CARS), default=0)
                    available_extra = best_color_count + loco_count - route.length
                # Long tunnels (4+): worth the risk, just need base cards
                # Short tunnels (1-3): require 1 extra card buffer
                min_extra = 0 if route.length >= 4 else 1
                if available_extra < min_extra:
                    continue
            claimable.append(route)
        return claimable

    def _would_complete_ticket(self, route: Route) -> List[Tuple[int, object]]:
        """Check if claiming a route would complete any ticket. Returns list of (value, ticket)."""
        builder = StationPartitionBuilder(ch_map.STATION_COUNT)
        for r in self.own_state.routes:
            builder.connect(r.station1, r.station2)
        builder.connect(route.station1, route.station2)
        new_conn = builder.build()

        completed = []
        for is_done, progress, remaining, path_routes, tval, ticket in self._ticket_info:
            if is_done:
                continue
            # Check if now connected
            for trip in ticket.trips:
                if new_conn.connected(trip.from_station, trip.to_station):
                    completed.append((trip.points, ticket))
                    break
        return completed

    def _score_route(self, route: Route) -> float:
        ridx = ROUTE_TO_IDX.get(route.id, -1)
        score = 0.0

        # Ticket relevance
        ticket_val = self._target_routes.get(ridx, 0)
        score += ticket_val * 10

        # Completing a ticket is extremely valuable
        completions = self._would_complete_ticket(route)
        for val, _ in completions:
            score += val * 50

        # Route claim points — heavily favor long routes
        score += route.claim_points() * 5

        # Trail extension: connects to existing network
        s1, s2 = route.station1.id, route.station2.id
        if self._my_stations:
            if s1 in self._my_stations or s2 in self._my_stations:
                score += route.length * 3
            if s1 in self._my_stations and s2 in self._my_stations:
                score += 2

        # Small tunnel penalty
        if route.level == Level.UNDERGROUND:
            score -= 5

        return score

    # ── Turn Decision ───────────────────────────────────────────────

    def next_turn(self) -> TurnKind:
        claimable = self._get_claimable()
        cars_left = self.own_state.car_count()
        hand_size = self.own_state.card_count

        is_endgame = cars_left < 10

        # Categorize claimable routes
        completing_routes = []
        ticket_long = []  # ticket-relevant, length 3+
        ticket_short = []  # ticket-relevant, length 1-2
        long_routes = []  # length 4+ (7-15 pts)
        medium_routes = []  # length 3 (4 pts)
        for r in claimable:
            ridx = ROUTE_TO_IDX.get(r.id, -1)
            if self._would_complete_ticket(r):
                completing_routes.append(r)
                continue

            if r.length >= 4:
                long_routes.append(r)
            elif r.length == 3:
                medium_routes.append(r)

            if ridx in self._target_routes:
                if r.length >= 3:
                    ticket_long.append(r)
                else:
                    ticket_short.append(r)

        # Priority 1: Claim route that completes a ticket (any length)
        if completing_routes:
            return TurnKind.CLAIM_ROUTE

        # Priority 2: Claim long routes (length 4+) — best pts/car ratio
        if long_routes:
            return TurnKind.CLAIM_ROUTE

        # Priority 3: Claim ticket-relevant routes (length 3+)
        if ticket_long:
            return TurnKind.CLAIM_ROUTE

        # Priority 4: Draw tickets (before drawing cards — tickets are very profitable)
        if self._ticket_info:
            n_done = sum(1 for info in self._ticket_info if info[0])
        else:
            n_done = 0
        if (n_done >= 1 and cars_left >= 12
                and self.game_state.can_draw_tickets()
                and self.game_state.last_player is None):
            return TurnKind.DRAW_TICKETS

        # Priority 5: Draw cards to accumulate (hand < 10, not endgame)
        if hand_size < 10 and self.game_state.can_draw_cards() and not is_endgame:
            return TurnKind.DRAW_CARDS

        # Priority 5.5: Claim medium routes (length 3)
        if medium_routes:
            return TurnKind.CLAIM_ROUTE

        # Priority 6: If hand is large (stuck drawing), claim any 2+ route
        if hand_size >= 15:
            decent = [r for r in claimable if r.length >= 2]
            if decent:
                return TurnKind.CLAIM_ROUTE

        # Priority 7: Endgame — claim anything with length >= 2
        if is_endgame:
            decent = [r for r in claimable if r.length >= 2]
            if decent:
                return TurnKind.CLAIM_ROUTE
            if self.game_state.can_draw_cards():
                return TurnKind.DRAW_CARDS
            if claimable:
                return TurnKind.CLAIM_ROUTE
            return TurnKind.DRAW_CARDS

        # Priority 8: Draw cards
        if self.game_state.can_draw_cards():
            return TurnKind.DRAW_CARDS

        # Fallback
        if claimable:
            return TurnKind.CLAIM_ROUTE
        if self.game_state.can_draw_tickets():
            return TurnKind.DRAW_TICKETS
        return TurnKind.DRAW_CARDS

    # ── Card Drawing ────────────────────────────────────────────────

    def draw_slot(self) -> int:
        self._draw_count += 1
        is_second = self._draw_count > 1

        # Check face-up cards
        face_up = {}
        for slot in constants.FACE_UP_CARD_SLOTS:
            card = self.game_state.card_state.face_up_card(slot)
            face_up[slot] = card

        # Score each slot
        best_slot = constants.DECK_SLOT
        best_score = 1.0  # Deck baseline

        for slot, card in face_up.items():
            score = 0.0
            if card == Card.LOCOMOTIVE:
                if is_second:
                    continue
                score = 8.0
            elif card in self._needed_colors:
                score = 5.0 + self._needed_colors[card]
            else:
                # Check if card matches any target route's color
                for ridx in self._target_routes:
                    route = ALL_ROUTES[ridx]
                    if route.color is not None and Card.of(route.color) == card:
                        score = max(score, 3.0)
                    elif route.color is None:
                        score = max(score, 1.5)
                if score == 0:
                    score = 0.5  # Any card has some value

            if score > best_score:
                best_score = score
                best_slot = slot

        return best_slot

    # ── Route Claiming ──────────────────────────────────────────────

    def claimed_route(self) -> Route:
        claimable = self._get_claimable()
        if not claimable:
            # Shouldn't happen but safety
            self._cached_route = ALL_ROUTES[0]
            return self._cached_route

        best = max(claimable, key=self._score_route)
        self._cached_route = best
        return best

    def initial_claim_cards(self) -> SortedBag:
        if not self._cached_route:
            return SortedBag()
        options = self.own_state.possible_claim_cards(self._cached_route)
        if not options:
            return SortedBag()
        # Prefer: fewest locos, then use colors we need LEAST for future routes
        def _card_cost(bag):
            loco_count = bag.count_of(Card.LOCOMOTIVE)
            # How much we'd miss these specific colored cards
            needed_cost = 0
            for card in bag:
                if card != Card.LOCOMOTIVE:
                    needed_cost += self._needed_colors.get(card, 0)
            return (loco_count, needed_cost)
        options.sort(key=_card_cost)
        return options[0]

    def choose_additional_cards(self, options: List[SortedBag]) -> SortedBag:
        if not options:
            if self._cached_route:
                self._failed_routes.add(self._cached_route.id)
            return SortedBag()
        # Sort by fewest locos
        options_sorted = sorted(options, key=lambda b: b.count_of(Card.LOCOMOTIVE))
        cheapest = options_sorted[0]
        # Abandon if additional cost is very high (3 cards) and route is short
        if self._cached_route and self._cached_route.length <= 3 and cheapest.size() >= 3:
            if self._cached_route:
                self._failed_routes.add(self._cached_route.id)
            return SortedBag()
        return cheapest
