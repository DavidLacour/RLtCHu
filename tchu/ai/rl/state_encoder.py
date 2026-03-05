"""Encode tCHu game state as a flat tensor for the MLP policy network.

Includes per-ticket shortest-path features and route-ticket relevance
for ticket-completion awareness.
"""

import heapq
import torch
from typing import Dict, List, Set, Tuple

from tchu.game.card import Card
from tchu.game.color import Color
from tchu.game.player_id import PlayerId
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.route import Route, Level
from tchu.game.sorted_bag import SortedBag
from tchu.game.station_partition import StationPartitionBuilder
from tchu.game import ch_map, constants

# --- Constants ---

CARD_TYPES: List[Card] = list(Card)  # 9 types, fixed order
NUM_CARD_TYPES = len(CARD_TYPES)     # 9
CARD_TO_IDX = {c: i for i, c in enumerate(CARD_TYPES)}

ALL_ROUTES: List[Route] = ch_map.ALL_ROUTES
NUM_ROUTES = len(ALL_ROUTES)  # 88
ROUTE_TO_IDX = {r.id: i for i, r in enumerate(ALL_ROUTES)}

# Action layout
ACTION_DRAW_DECK = 0
ACTION_DRAW_SLOT_BASE = 1   # 1..5
ACTION_CLAIM_ROUTE_BASE = 6  # 6..93
ACTION_DRAW_TICKETS = 6 + NUM_ROUTES  # 94

# Ticket selection actions (used in "choose_tickets" mode)
# When offered N tickets (sorted by value desc), choose which to keep:
ACTION_TICKET_KEEP_BASE = ACTION_DRAW_TICKETS + 1  # 95
# 95: keep ticket 0 only
# 96: keep ticket 1 only
# 97: keep ticket 2 only
# 98: keep tickets 0,1
# 99: keep tickets 0,2
# 100: keep tickets 1,2
# 101: keep tickets 0,1,2
ACTION_DIM = ACTION_TICKET_KEEP_BASE + 7  # 102

# Mapping from ticket-keep action index to set of kept ticket indices
TICKET_KEEP_SETS = {
    0: frozenset({0}),
    1: frozenset({1}),
    2: frozenset({2}),
    3: frozenset({0, 1}),
    4: frozenset({0, 2}),
    5: frozenset({1, 2}),
    6: frozenset({0, 1, 2}),
}

MAX_TICKETS = 5  # Max tickets to encode individually
MAX_OFFERED_TICKETS = 3  # Max tickets offered at once

# State layout (477 dims)
# --- ORIGINAL (271 dims) ---
# 0-8:     my hand card counts (9)
# 9-53:    face-up cards one-hot (5 * 9 = 45)
# 54-55:   deck_size, discard_size (2)
# 56-143:  route ownership (88)
# 144-149: my_cars, opp_cars, my_cards, opp_cards, my_points, opp_points (6)
# 150:     is_last_round (1)
# 151-155: ticket_pos, ticket_neg, ticket_frac, my_tickets, opp_tickets (5)
# 156-157: decision_type one-hot (2)
# 158-182: per-ticket features (5 tickets × 5 = 25)
#   [is_completed, ticket_value, progress_ratio, remaining_norm, is_blocked]
# 183-270: route-ticket relevance (88)
# --- NEW FEATURES (v3, 180 dims) ---
# 271-358: route is_tunnel flag (88) — critical for risk assessment
# 359-446: route color match with hand (88) — cards_in_hand / route_length for each route's color
# 447-448: longest trail (my_trail/30, opp_trail/30)
# 449:     longest trail lead ((mine - opp) / 30)
# 450:     game progress (total_routes_claimed / 88)
# 451-458: card color deficit for ticket routes (8 wagon colors: need - have, normalized)
# 459:     tunnel claimable count / total claimable
# 460:     double route blocked count (routes where partner is opponent-claimed)
# --- TICKET SELECTION FEATURES (v4, 16 dims) ---
# 461:     is_choose_tickets mode (1)
# 462-476: offered ticket features (3 tickets × 5 = 15)
#   [ticket_value, progress_ratio, remaining_norm, is_already_completed, synergy_with_owned]
STATE_DIM = 477


# ============================================================================
# Precomputed board graph (51 nodes, 88 edges — built once at import time)
# ============================================================================

def _build_board_adj() -> Dict[int, List[Tuple[int, int, int]]]:
    """Build adjacency list. adj[station_id] = [(neighbor_id, route_length, route_idx)]."""
    adj: Dict[int, List[Tuple[int, int, int]]] = {}
    for idx, route in enumerate(ALL_ROUTES):
        s1, s2 = route.station1.id, route.station2.id
        adj.setdefault(s1, []).append((s2, route.length, idx))
        adj.setdefault(s2, []).append((s1, route.length, idx))
    return adj


def _precompute_all_pairs_dist(adj: dict, num_stations: int) -> Dict[Tuple[int, int], float]:
    """Dijkstra all-pairs shortest path distances on full board."""
    dist: Dict[Tuple[int, int], float] = {}
    for src in range(num_stations):
        if src not in adj:
            continue
        d = {src: 0.0}
        pq = [(0.0, src)]
        while pq:
            cost, u = heapq.heappop(pq)
            if cost > d.get(u, float('inf')):
                continue
            for v, w, _ in adj.get(u, []):
                nc = cost + w
                if nc < d.get(v, float('inf')):
                    d[v] = nc
                    heapq.heappush(pq, (nc, v))
        for dst, c in d.items():
            if src != dst:
                dist[(src, dst)] = c
    return dist


BOARD_ADJ = _build_board_adj()
ALL_PAIRS_DIST = _precompute_all_pairs_dist(BOARD_ADJ, ch_map.STATION_COUNT)


def _mst_cost(station_ids: list) -> float:
    """Minimum spanning tree cost over stations using precomputed distances."""
    if len(station_ids) <= 1:
        return 0.0
    in_tree = {station_ids[0]}
    remaining = set(station_ids[1:])
    total = 0.0
    while remaining:
        best_cost = float('inf')
        best_node = None
        for u in in_tree:
            for v in remaining:
                d = ALL_PAIRS_DIST.get((u, v), ALL_PAIRS_DIST.get((v, u), float('inf')))
                if d < best_cost:
                    best_cost = d
                    best_node = v
        if best_node is None:
            break
        in_tree.add(best_node)
        remaining.discard(best_node)
        total += best_cost
    return total


def best_ticket_combo(tickets: list, n_keep: int) -> list:
    """Select n_keep tickets with best synergy: high value relative to MST cost.

    For each C(len,n_keep) combination, score = total_value / (mst_cost + 1).
    MST cost captures geographic spread — lower = tickets share routes.
    """
    from itertools import combinations

    if len(tickets) <= n_keep:
        return list(tickets)

    best_combo = None
    best_score = -float('inf')

    for combo in combinations(tickets, n_keep):
        endpoints = set()
        total_value = 0

        for ticket in combo:
            # Use the easiest trip (shortest path) for each ticket
            best_trip = min(
                ticket.trips,
                key=lambda t: ALL_PAIRS_DIST.get(
                    (t.from_station.id, t.to_station.id),
                    ALL_PAIRS_DIST.get((t.to_station.id, t.from_station.id), 99)
                ),
            )
            endpoints.add(best_trip.from_station.id)
            endpoints.add(best_trip.to_station.id)
            total_value += best_trip.points

        mst = _mst_cost(list(endpoints))
        score = total_value / (mst + 1)

        if score > best_score:
            best_score = score
            best_combo = combo

    return list(best_combo)


# Precomputed static route properties (never change during a game)
ROUTE_IS_TUNNEL = torch.tensor(
    [1.0 if r.level == Level.UNDERGROUND else 0.0 for r in ALL_ROUTES],
    dtype=torch.float32,
)
ROUTE_LENGTH_NORM = torch.tensor(
    [r.length / 6.0 for r in ALL_ROUTES], dtype=torch.float32,
)
# Route color → Card mapping (None = neutral)
ROUTE_COLOR_CARD = []
for _r in ALL_ROUTES:
    if _r.color is not None:
        ROUTE_COLOR_CARD.append(Card.of(_r.color))
    else:
        ROUTE_COLOR_CARD.append(None)

# Double route detection: routes between same station pair
_STATION_PAIR_ROUTES: Dict[Tuple[int, int], List[int]] = {}
for _i, _r in enumerate(ALL_ROUTES):
    pair = (min(_r.station1.id, _r.station2.id), max(_r.station1.id, _r.station2.id))
    _STATION_PAIR_ROUTES.setdefault(pair, []).append(_i)
DOUBLE_ROUTE_PARTNER: Dict[int, int] = {}  # route_idx → partner_idx (if double)
for _pair_routes in _STATION_PAIR_ROUTES.values():
    if len(_pair_routes) == 2:
        DOUBLE_ROUTE_PARTNER[_pair_routes[0]] = _pair_routes[1]
        DOUBLE_ROUTE_PARTNER[_pair_routes[1]] = _pair_routes[0]


# ============================================================================
# Runtime graph utilities
# ============================================================================

def _build_available_adj(
    my_route_ids: Set[str], opp_route_ids: Set[str]
) -> Dict[int, List[Tuple[int, int, int]]]:
    """Adjacency for my routes (weight=0) + unclaimed routes (weight=length).

    Opponent routes are excluded entirely.
    """
    adj: Dict[int, List[Tuple[int, int, int]]] = {}
    for idx, route in enumerate(ALL_ROUTES):
        if route.id in opp_route_ids:
            continue
        s1, s2 = route.station1.id, route.station2.id
        w = 0 if route.id in my_route_ids else route.length
        adj.setdefault(s1, []).append((s2, w, idx))
        adj.setdefault(s2, []).append((s1, w, idx))
    return adj


def _dijkstra_with_path(
    adj: dict, src: int, dst: int
) -> Tuple[float, Set[int]]:
    """Shortest path src→dst. Returns (distance, {route_indices_on_path})."""
    if src == dst:
        return 0.0, set()

    dist = {src: 0.0}
    prev: Dict[int, Tuple[int, int]] = {}  # node → (parent, route_idx)
    pq = [(0.0, src)]

    while pq:
        d, u = heapq.heappop(pq)
        if u == dst:
            routes: Set[int] = set()
            node = dst
            while node in prev:
                parent, ridx = prev[node]
                routes.add(ridx)
                node = parent
            return d, routes
        if d > dist.get(u, float('inf')):
            continue
        for v, w, ridx in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, float('inf')):
                dist[v] = nd
                prev[v] = (u, ridx)
                heapq.heappush(pq, (nd, v))

    return float('inf'), set()


def _best_trip_progress(ticket, connectivity, avail_adj):
    """For a ticket, find best trip's progress info.

    Handles multi-trip tickets efficiently: groups by point value,
    picks closest pair per group (via precomputed distances).

    Returns: (is_completed, best_progress, best_remaining, best_path_routes, ticket_value)
    """
    # Group trips by point value to avoid O(n²) Dijkstra on country tickets
    trips_by_pts: Dict[int, list] = {}
    for trip in ticket.trips:
        trips_by_pts.setdefault(trip.points, []).append(trip)

    ticket_value = max(trips_by_pts.keys())
    best_progress = -1.0
    best_remaining = 30.0
    best_path_routes: Set[int] = set()

    # Check highest-value groups first
    for pts in sorted(trips_by_pts.keys(), reverse=True):
        group = trips_by_pts[pts]

        # Check if any trip in this group is completed
        for trip in group:
            if connectivity.connected(trip.from_station, trip.to_station):
                return True, 1.0, 0.0, set(), ticket_value

        # Find closest pair using precomputed distances
        best_trip = None
        best_pre_dist = float('inf')
        for trip in group:
            s1, s2 = trip.from_station.id, trip.to_station.id
            d = ALL_PAIRS_DIST.get((s1, s2), ALL_PAIRS_DIST.get((s2, s1), 99.0))
            if d < best_pre_dist:
                best_pre_dist = d
                best_trip = trip

        if best_trip is None:
            continue

        # Run Dijkstra only for the closest candidate
        s1, s2 = best_trip.from_station.id, best_trip.to_station.id
        total = best_pre_dist
        remaining, path_routes = _dijkstra_with_path(avail_adj, s1, s2)

        if remaining < float('inf') and total > 0:
            progress = 1.0 - (remaining / total)
            if progress > best_progress:
                best_progress = progress
                best_remaining = remaining
                best_path_routes = path_routes

    is_blocked = best_progress < 0
    return False, max(best_progress, 0.0), best_remaining, best_path_routes, ticket_value


# ============================================================================
# Combined ticket computation (shared by PBRS and state encoding)
# ============================================================================

def compute_ticket_data(
    own_state: PlayerState,
    game_state: PublicGameState,
    own_id: PlayerId,
) -> dict:
    """Compute all ticket features in one pass. Returns dict with:

    - 'phi': float, PBRS potential
    - 'per_ticket': list of (is_done, progress, remaining, path_routes, tval)
    - 'route_ticket_value': list[float] of length NUM_ROUTES
    """
    tickets = own_state.tickets()
    if not tickets:
        return {'phi': 0.0, 'per_ticket': [], 'route_ticket_value': [0.0] * NUM_ROUTES}

    builder = StationPartitionBuilder(ch_map.STATION_COUNT)
    for route in own_state.routes:
        builder.connect(route.station1, route.station2)
    connectivity = builder.build()

    my_route_ids = {r.id for r in own_state.routes}
    opp_pub = game_state.player_state(own_id.next())
    opp_route_ids = {r.id for r in opp_pub.routes}
    avail_adj = _build_available_adj(my_route_ids, opp_route_ids)

    # Sort by value (highest first)
    tickets_list = sorted(
        tickets,
        key=lambda t: max(trip.points for trip in t.trips),
        reverse=True,
    )

    phi = 0.0
    per_ticket = []
    route_ticket_value = [0.0] * NUM_ROUTES

    for ticket in tickets_list:
        is_done, progress, remaining, path_routes, tval = _best_trip_progress(
            ticket, connectivity, avail_adj
        )
        per_ticket.append((is_done, progress, remaining, path_routes, tval))

        # Phi computation
        if is_done:
            phi += tval
        elif progress > 0:
            phi += tval * progress * 0.5
        else:
            phi -= tval * 0.3

        # Route relevance accumulation
        if not is_done:
            for ridx in path_routes:
                if ALL_ROUTES[ridx].id not in my_route_ids:
                    route_ticket_value[ridx] += tval

    return {
        'phi': phi,
        'per_ticket': per_ticket,
        'route_ticket_value': route_ticket_value,
        # Cache connectivity info for encode_state aggregate section
        'connectivity': connectivity,
        'tickets_list': tickets_list,
    }


def compute_ticket_phi(
    own_state: PlayerState,
    game_state: PublicGameState,
    own_id: PlayerId,
) -> float:
    """Convenience wrapper: just return the phi value."""
    return compute_ticket_data(own_state, game_state, own_id)['phi']


# ============================================================================
# State encoding
# ============================================================================

def encode_state(
    game_state: PublicGameState,
    own_state: PlayerState,
    own_id: PlayerId,
    decision_type: str = "main",
    ticket_data: dict = None,
    offered_tickets: list = None,
) -> torch.Tensor:
    """Encode the observable game state as a flat float tensor.

    Args:
        game_state: The public game state.
        own_state: The current player's full private state.
        own_id: The current player's ID.
        decision_type: "main", "second_draw", or "choose_tickets".
        ticket_data: Precomputed from compute_ticket_data() to avoid
            recomputing graph features. If None, computed internally.
        offered_tickets: List of Ticket objects being offered (for choose_tickets mode).

    Returns:
        FloatTensor of shape (STATE_DIM,).
    """
    state = torch.zeros(STATE_DIM, dtype=torch.float32)
    opp_id = own_id.next()
    opp_pub = game_state.player_state(opp_id)
    my_pub = game_state.player_state(own_id)

    # 0-8: My hand card counts (normalized by /12)
    for card in own_state.cards():
        idx = CARD_TO_IDX[card]
        state[idx] += 1.0 / 12.0

    # 9-53: Face-up cards (5 slots × 9 one-hot)
    for slot in range(constants.FACE_UP_CARDS_COUNT):
        card = game_state.card_state.face_up_card(slot)
        card_idx = CARD_TO_IDX[card]
        state[9 + slot * NUM_CARD_TYPES + card_idx] = 1.0

    # 54-55: Deck and discard sizes
    state[54] = game_state.card_state.deck_size / 110.0
    state[55] = game_state.card_state.discards_size / 110.0

    # 56-143: Route ownership (-1=opp, 0=free, +1=mine)
    my_route_ids: Set[str] = {r.id for r in own_state.routes}
    opp_route_ids: Set[str] = {r.id for r in opp_pub.routes}
    for i, route in enumerate(ALL_ROUTES):
        if route.id in my_route_ids:
            state[56 + i] = 1.0
        elif route.id in opp_route_ids:
            state[56 + i] = -1.0

    # 144-149: Resource counts
    state[144] = my_pub.car_count() / 40.0
    state[145] = opp_pub.car_count() / 40.0
    state[146] = own_state.card_count / 20.0
    state[147] = opp_pub.card_count / 20.0
    state[148] = my_pub.claim_points() / 100.0
    state[149] = opp_pub.claim_points() / 100.0

    # 150: Is last round
    state[150] = 1.0 if game_state.last_player is not None else 0.0

    # Compute ticket data (reuse cached if available)
    tickets = own_state.tickets()
    if ticket_data is None and len(tickets) > 0:
        ticket_data = compute_ticket_data(own_state, game_state, own_id)

    # 151-155: Aggregate ticket information
    if len(tickets) > 0 and ticket_data is not None:
        connectivity = ticket_data['connectivity']

        pos_total = 0.0
        neg_total = 0.0
        completed = 0
        for ticket in tickets:
            pts = ticket.points(connectivity)
            if pts > 0:
                pos_total += pts
                completed += 1
            else:
                neg_total += pts

        state[151] = pos_total / 50.0
        state[152] = neg_total / 50.0  # negative value
        state[153] = completed / len(tickets)
        state[154] = len(tickets) / 10.0

    state[155] = opp_pub.ticket_count / 10.0

    # 156-157: Decision type one-hot (main / second_draw)
    # (choose_tickets mode uses dim 461 instead)
    if decision_type == "main":
        state[156] = 1.0
    elif decision_type == "second_draw":
        state[157] = 1.0

    # 158-182: Per-ticket features (MAX_TICKETS × 5 = 25 dims)
    # 183-270: Route-ticket relevance (88 dims)
    if ticket_data is not None and ticket_data['per_ticket']:
        per_ticket = ticket_data['per_ticket']
        route_ticket_value = ticket_data['route_ticket_value']

        for ti in range(min(len(per_ticket), MAX_TICKETS)):
            base = 158 + ti * 5
            is_done, progress, remaining, _, tval = per_ticket[ti]

            state[base + 0] = 1.0 if is_done else 0.0
            state[base + 1] = tval / 15.0
            state[base + 2] = progress
            state[base + 3] = min(remaining, 30.0) / 30.0
            state[base + 4] = 1.0 if (not is_done and progress == 0.0) else 0.0

        # 183-270: Route-ticket relevance
        for ri in range(NUM_ROUTES):
            if route_ticket_value[ri] > 0:
                state[183 + ri] = min(route_ticket_value[ri] / 15.0, 3.0)

    # ===================================================================
    # NEW FEATURES (v3) — dims 271+
    # ===================================================================

    # 271-358: Route is_tunnel flag (static, precomputed)
    state[271:271 + NUM_ROUTES] = ROUTE_IS_TUNNEL

    # 359-446: Route color match with hand — how well can I claim each route?
    hand_counts = _count_hand(own_state.cards())
    loco_count = hand_counts.get(Card.LOCOMOTIVE, 0)
    for i, route in enumerate(ALL_ROUTES):
        color_card = ROUTE_COLOR_CARD[i]
        if color_card is not None:
            # Colored route: cards of that color + locos vs length
            available = hand_counts.get(color_card, 0) + loco_count
        else:
            # Neutral route: best single color + locos vs length
            best_color = max(
                (hand_counts.get(c, 0) for c in Card if c != Card.LOCOMOTIVE),
                default=0,
            )
            available = best_color + loco_count
        state[359 + i] = min(available / max(route.length, 1), 2.0)

    # 447-448: Longest trail for both players
    from tchu.game.trail import Trail
    my_trail_len = Trail.longest(list(own_state.routes)).length if own_state.routes else 0
    opp_trail_len = Trail.longest(list(opp_pub.routes)).length if opp_pub.routes else 0
    state[447] = my_trail_len / 30.0
    state[448] = opp_trail_len / 30.0

    # 449: Longest trail lead
    state[449] = (my_trail_len - opp_trail_len) / 30.0

    # 450: Game progress (fraction of routes claimed)
    total_claimed = len(own_state.routes) + len(opp_pub.routes)
    state[450] = total_claimed / NUM_ROUTES

    # 451-458: Card color deficit for ticket-relevant routes (8 wagon colors)
    # For each color: sum of cards needed on ticket paths minus cards in hand
    if ticket_data is not None and ticket_data['route_ticket_value']:
        route_tv = ticket_data['route_ticket_value']
        color_need = [0.0] * 8  # 8 wagon colors
        for ri in range(NUM_ROUTES):
            if route_tv[ri] > 0 and ALL_ROUTES[ri].id not in my_route_ids:
                rc = ROUTE_COLOR_CARD[ri]
                if rc is not None and rc != Card.LOCOMOTIVE:
                    cidx = list(Card).index(rc)
                    if cidx < 8:  # Wagon colors only
                        color_need[cidx] += ALL_ROUTES[ri].length
        for ci in range(8):
            card_c = list(Card)[ci]
            have = hand_counts.get(card_c, 0)
            state[451 + ci] = max(min((color_need[ci] - have) / 10.0, 1.0), -1.0)

    # 459: Tunnel fraction of claimable routes
    tunnel_claimable = 0
    total_claimable = 0
    for i, route in enumerate(ALL_ROUTES):
        if route.id not in my_route_ids and route.id not in opp_route_ids:
            if _can_claim_fast(route, own_state.car_count(), hand_counts):
                total_claimable += 1
                if route.level == Level.UNDERGROUND:
                    tunnel_claimable += 1
    state[459] = tunnel_claimable / max(total_claimable, 1)

    # 460: Double route blocking — how many of my potential double routes are blocked?
    blocked_doubles = 0
    for ri, partner_ri in DOUBLE_ROUTE_PARTNER.items():
        if ALL_ROUTES[partner_ri].id in opp_route_ids and ALL_ROUTES[ri].id not in my_route_ids:
            blocked_doubles += 1
    state[460] = blocked_doubles / max(len(DOUBLE_ROUTE_PARTNER), 1)

    # ===================================================================
    # TICKET SELECTION FEATURES — dims 461-476
    # ===================================================================

    if decision_type == "choose_tickets" and offered_tickets:
        state[461] = 1.0  # choose_tickets mode flag

        # Build connectivity if not already available
        if ticket_data is not None and 'connectivity' in ticket_data:
            connectivity_sel = ticket_data['connectivity']
        else:
            builder_sel = StationPartitionBuilder(ch_map.STATION_COUNT)
            for route in own_state.routes:
                builder_sel.connect(route.station1, route.station2)
            connectivity_sel = builder_sel.build()
        avail_adj_sel = _build_available_adj(my_route_ids, opp_route_ids)

        # Encode each offered ticket (up to 3)
        # Sort by value descending (highest value first)
        sorted_offered = sorted(
            offered_tickets,
            key=lambda t: max(trip.points for trip in t.trips),
            reverse=True,
        )

        # Existing ticket endpoints for synergy detection
        owned_endpoints = set()
        if tickets:
            for ticket in tickets:
                for trip in ticket.trips:
                    owned_endpoints.add(trip.from_station.id)
                    owned_endpoints.add(trip.to_station.id)

        for ti, ticket in enumerate(sorted_offered[:MAX_OFFERED_TICKETS]):
            base = 462 + ti * 5
            is_done_o, progress_o, remaining_o, _, tval_o = _best_trip_progress(
                ticket, connectivity_sel, avail_adj_sel
            )
            state[base + 0] = tval_o / 15.0  # ticket value
            state[base + 1] = progress_o  # progress ratio
            state[base + 2] = min(remaining_o, 30.0) / 30.0  # remaining distance
            state[base + 3] = 1.0 if is_done_o else 0.0  # already completed
            # Synergy: does this ticket share endpoints with owned tickets?
            ticket_endpoints = set()
            for trip in ticket.trips:
                ticket_endpoints.add(trip.from_station.id)
                ticket_endpoints.add(trip.to_station.id)
            state[base + 4] = 1.0 if ticket_endpoints & owned_endpoints else 0.0

    return state


# ============================================================================
# Lightweight encoder for MCTS internal nodes
# ============================================================================

def encode_state_mcts(
    game_state: PublicGameState,
    own_state: PlayerState,
    own_id: PlayerId,
) -> torch.Tensor:
    """Fast state encoding that skips expensive ticket Dijkstra and trail computation.

    ~3-4x faster than full encode_state. Used for MCTS internal node evaluation
    where approximate NN estimates are sufficient. Training data (root nodes)
    still uses the full encode_state.

    Zeros out: dims 151-270 (ticket features), 447-449 (trail), 451-458 (card deficit).
    """
    state = torch.zeros(STATE_DIM, dtype=torch.float32)
    opp_id = own_id.next()
    opp_pub = game_state.player_state(opp_id)
    my_pub = game_state.player_state(own_id)

    # 0-8: My hand card counts (normalized by /12)
    for card in own_state.cards():
        idx = CARD_TO_IDX[card]
        state[idx] += 1.0 / 12.0

    # 9-53: Face-up cards (5 slots × 9 one-hot)
    for slot in range(constants.FACE_UP_CARDS_COUNT):
        card = game_state.card_state.face_up_card(slot)
        card_idx = CARD_TO_IDX[card]
        state[9 + slot * NUM_CARD_TYPES + card_idx] = 1.0

    # 54-55: Deck and discard sizes
    state[54] = game_state.card_state.deck_size / 110.0
    state[55] = game_state.card_state.discards_size / 110.0

    # 56-143: Route ownership (-1=opp, 0=free, +1=mine)
    my_route_ids: Set[str] = {r.id for r in own_state.routes}
    opp_route_ids: Set[str] = {r.id for r in opp_pub.routes}
    for i, route in enumerate(ALL_ROUTES):
        if route.id in my_route_ids:
            state[56 + i] = 1.0
        elif route.id in opp_route_ids:
            state[56 + i] = -1.0

    # 144-149: Resource counts
    state[144] = my_pub.car_count() / 40.0
    state[145] = opp_pub.car_count() / 40.0
    state[146] = own_state.card_count / 20.0
    state[147] = opp_pub.card_count / 20.0
    state[148] = my_pub.claim_points() / 100.0
    state[149] = opp_pub.claim_points() / 100.0

    # 150: Is last round
    state[150] = 1.0 if game_state.last_player is not None else 0.0

    # 151-270: SKIPPED (ticket features — require expensive Dijkstra)

    # 156-157: Decision type (always "main" in MCTS)
    state[156] = 1.0

    # 271-358: Route is_tunnel flag (static, precomputed)
    state[271:271 + NUM_ROUTES] = ROUTE_IS_TUNNEL

    # 359-446: Route color match with hand
    hand_counts = _count_hand(own_state.cards())
    loco_count = hand_counts.get(Card.LOCOMOTIVE, 0)
    for i, route in enumerate(ALL_ROUTES):
        color_card = ROUTE_COLOR_CARD[i]
        if color_card is not None:
            available = hand_counts.get(color_card, 0) + loco_count
        else:
            best_color = max(
                (hand_counts.get(c, 0) for c in Card if c != Card.LOCOMOTIVE),
                default=0,
            )
            available = best_color + loco_count
        state[359 + i] = min(available / max(route.length, 1), 2.0)

    # 447-449: SKIPPED (trail features — Trail.longest() is expensive)

    # 450: Game progress (fraction of routes claimed)
    total_claimed = len(own_state.routes) + len(opp_pub.routes)
    state[450] = total_claimed / NUM_ROUTES

    # 451-458: SKIPPED (card deficit — needs ticket_data)

    # 459: Tunnel fraction of claimable routes
    tunnel_claimable = 0
    total_claimable = 0
    for i, route in enumerate(ALL_ROUTES):
        if route.id not in my_route_ids and route.id not in opp_route_ids:
            if _can_claim_fast(route, own_state.car_count(), hand_counts):
                total_claimable += 1
                if route.level == Level.UNDERGROUND:
                    tunnel_claimable += 1
    state[459] = tunnel_claimable / max(total_claimable, 1)

    # 460: Double route blocking
    blocked_doubles = 0
    for ri, partner_ri in DOUBLE_ROUTE_PARTNER.items():
        if ALL_ROUTES[partner_ri].id in opp_route_ids and ALL_ROUTES[ri].id not in my_route_ids:
            blocked_doubles += 1
    state[460] = blocked_doubles / max(len(DOUBLE_ROUTE_PARTNER), 1)

    return state


def encode_state_mcts_tickets(
    game_state: PublicGameState,
    own_state: PlayerState,
    own_id: PlayerId,
    cached_ticket_data: dict,
) -> torch.Tensor:
    """MCTS encoder WITH ticket awareness — uses cached ticket data from root.

    Adds to the base MCTS encoding:
    - Ticket completion status (cheap union-find recheck, O(num_routes))
    - Ticket values and per-ticket features (from cache, updated completion)
    - Route-ticket relevance (from cache — which unclaimed routes help tickets)
    - Card color deficit (from cache)

    ~2x faster than full encode_state (skips Dijkstra), but the NN can now
    see tickets during MCTS tree search.
    """
    # Start with base MCTS encoding (everything except tickets + trail)
    state = encode_state_mcts(game_state, own_state, own_id)

    tickets = own_state.tickets()
    if not tickets or not cached_ticket_data or not cached_ticket_data.get('per_ticket'):
        return state

    # Cheap connectivity recheck via union-find (O(num_routes))
    builder = StationPartitionBuilder(ch_map.STATION_COUNT)
    for route in own_state.routes:
        builder.connect(route.station1, route.station2)
    connectivity = builder.build()

    # 151-155: Aggregate ticket info (recomputed with current connectivity)
    pos_total = 0.0
    neg_total = 0.0
    completed = 0
    for ticket in tickets:
        pts = ticket.points(connectivity)
        if pts > 0:
            pos_total += pts
            completed += 1
        else:
            neg_total += pts

    state[151] = pos_total / 50.0
    state[152] = neg_total / 50.0
    state[153] = completed / len(tickets)
    state[154] = len(tickets) / 10.0

    opp_pub = game_state.player_state(own_id.next())
    state[155] = opp_pub.ticket_count / 10.0

    # 158-182: Per-ticket features — use cached progress/value, recheck completion
    cached_tickets_list = cached_ticket_data.get('tickets_list', [])
    per_ticket = cached_ticket_data['per_ticket']

    # Match current tickets to cached data by identity
    cached_map = {}
    for ti, (ticket, pt_data) in enumerate(zip(cached_tickets_list, per_ticket)):
        cached_map[id(ticket)] = (ti, pt_data)

    ti_out = 0
    for ticket in sorted(tickets, key=lambda t: max(trip.points for trip in t.trips), reverse=True):
        if ti_out >= MAX_TICKETS:
            break
        base = 158 + ti_out * 5

        # Check if this ticket is in cache
        if id(ticket) in cached_map:
            _, (_, progress, remaining, _, tval) = cached_map[id(ticket)]
        else:
            # New ticket drawn during simulation — use basic info
            tval = max(trip.points for trip in ticket.trips)
            progress = 0.0
            remaining = 15.0

        # Recheck completion with current connectivity
        is_done = any(
            connectivity.connected(trip.from_station, trip.to_station)
            for trip in ticket.trips
        )
        if is_done:
            progress = 1.0
            remaining = 0.0

        state[base + 0] = 1.0 if is_done else 0.0
        state[base + 1] = tval / 15.0
        state[base + 2] = progress
        state[base + 3] = min(remaining, 30.0) / 30.0
        state[base + 4] = 1.0 if (not is_done and progress == 0.0) else 0.0
        ti_out += 1

    # 183-270: Route-ticket relevance (from cache — approximate but valuable)
    my_route_ids = {r.id for r in own_state.routes}
    route_tv = cached_ticket_data['route_ticket_value']
    for ri in range(NUM_ROUTES):
        if route_tv[ri] > 0 and ALL_ROUTES[ri].id not in my_route_ids:
            state[183 + ri] = min(route_tv[ri] / 15.0, 3.0)

    # 451-458: Card color deficit (from cache)
    hand_counts = _count_hand(own_state.cards())
    for ri in range(NUM_ROUTES):
        if route_tv[ri] > 0 and ALL_ROUTES[ri].id not in my_route_ids:
            rc = ROUTE_COLOR_CARD[ri]
            if rc is not None and rc != Card.LOCOMOTIVE:
                cidx = list(Card).index(rc)
                if cidx < 8:
                    need = ALL_ROUTES[ri].length
                    have = hand_counts.get(rc, 0)
                    state[451 + cidx] += max(min((need - have) / 10.0, 1.0), -1.0)

    return state


# ============================================================================
# MEGA state encoder — richer features for ticket-aware training
# ============================================================================

NUM_STATIONS = ch_map.STATION_COUNT  # 51

# Precompute route → station mapping
ROUTE_STATIONS = [(r.station1.id, r.station2.id) for r in ALL_ROUTES]

# Mega state layout:
# 0-460:     base STATE_DIM features (same as encode_state)
# 461-512:   per-city: my_connected (51) — is city reachable in my network?
# 513-563:   per-city: opp_connected (51)
# 564-614:   per-city: my_degree (51) — how many of my routes touch this city
# 615-665:   per-city: is_ticket_endpoint (51) — is this city an endpoint of my tickets?
# 666-753:   per-route: would_complete_ticket (88) — does claiming this complete a ticket?
# 754-841:   per-route: claimable_by_me (88) — can I claim this route now?
# 842-929:   per-route: route_points_norm (88) — claim_points / 15
# 930-979:   per-ticket: endpoint_station_pair (5 × 2 × 5) = 50 — one-hot endpoints
#   Actually: 5 tickets × 10 features each = 50
#   [from_station/51, to_station/51, value/15, is_done, progress, remaining/30,
#    routes_needed, is_critical(only 1 path left), my_cards_for_next_route/6, opp_blocking_routes]
MEGA_STATE_DIM = 461 + 51 * 4 + 88 * 3 + 50  # 461 + 204 + 264 + 50 = 979


def encode_state_mega(
    game_state: PublicGameState,
    own_state: PlayerState,
    own_id: PlayerId,
    decision_type: str = "main",
    ticket_data: dict = None,
) -> torch.Tensor:
    """Mega state encoder with rich city/route/ticket features.

    Extends the base 461-dim encoding with:
    - Per-city connectivity and degree (204 dims)
    - Per-route ticket completion signals (264 dims)
    - Enhanced per-ticket features (50 dims)
    Total: 979 dims.
    """
    # Start with full base encoding
    state = torch.zeros(MEGA_STATE_DIM, dtype=torch.float32)

    # Copy base encoding into first 461 dims
    base = encode_state(game_state, own_state, own_id, decision_type, ticket_data)
    state[:STATE_DIM] = base

    opp_id = own_id.next()
    opp_pub = game_state.player_state(opp_id)

    my_route_ids: Set[str] = {r.id for r in own_state.routes}
    opp_route_ids: Set[str] = {r.id for r in opp_pub.routes}

    # --- Build connectivity via union-find ---
    my_builder = StationPartitionBuilder(NUM_STATIONS)
    for route in own_state.routes:
        my_builder.connect(route.station1, route.station2)
    my_connectivity = my_builder.build()

    opp_builder = StationPartitionBuilder(NUM_STATIONS)
    for route in opp_pub.routes:
        opp_builder.connect(route.station1, route.station2)
    opp_connectivity = opp_builder.build()

    # Collect station sets connected to player networks
    my_stations: Set[int] = set()
    for route in own_state.routes:
        my_stations.add(route.station1.id)
        my_stations.add(route.station2.id)

    opp_stations: Set[int] = set()
    for route in opp_pub.routes:
        opp_stations.add(route.station1.id)
        opp_stations.add(route.station2.id)

    # --- Per-city features (dims 461-665) ---
    # 461-511: my_connected — is this city in my route network?
    for sid in my_stations:
        state[461 + sid] = 1.0

    # 512-562: opp_connected
    for sid in opp_stations:
        state[512 + sid] = 1.0

    # 563-613: my_degree — how many of my routes touch this city (/6)
    for route in own_state.routes:
        state[563 + route.station1.id] += 1.0 / 6.0
        state[563 + route.station2.id] += 1.0 / 6.0

    # 614-664: is_ticket_endpoint — is this city an endpoint of any of my tickets?
    tickets = own_state.tickets()
    ticket_endpoints: Set[int] = set()
    if tickets:
        for ticket in tickets:
            for trip in ticket.trips:
                ticket_endpoints.add(trip.from_station.id)
                ticket_endpoints.add(trip.to_station.id)
    for sid in ticket_endpoints:
        state[614 + sid] = 1.0

    # --- Per-route features (dims 665-928) ---
    hand_counts = _count_hand(own_state.cards())
    car_count = own_state.car_count()
    claimed_ids = {r.id for r in game_state.claimed_routes()}

    for ri, route in enumerate(ALL_ROUTES):
        s1, s2 = route.station1.id, route.station2.id

        # 665-752: would_complete_ticket — if I claim this, does it connect ticket endpoints?
        if route.id not in claimed_ids and route.id not in my_route_ids:
            # Simulate claiming this route: would any incomplete ticket become connected?
            if tickets:
                # Temporarily connect s1-s2 in my network
                test_builder = StationPartitionBuilder(NUM_STATIONS)
                for my_route in own_state.routes:
                    test_builder.connect(my_route.station1, my_route.station2)
                test_builder.connect(route.station1, route.station2)
                test_conn = test_builder.build()

                for ticket in tickets:
                    # Skip already completed tickets
                    if any(my_connectivity.connected(t.from_station, t.to_station)
                           for t in ticket.trips):
                        continue
                    # Check if claiming this route completes the ticket
                    if any(test_conn.connected(t.from_station, t.to_station)
                           for t in ticket.trips):
                        state[665 + ri] = 1.0
                        break

        # 753-840: claimable_by_me
        if route.id not in claimed_ids and _can_claim_fast(route, car_count, hand_counts):
            state[753 + ri] = 1.0

        # 841-928: route_points_norm
        state[841 + ri] = route.claim_points() / 15.0

    # --- Enhanced per-ticket features (dims 929-978, 5 tickets × 10) ---
    if tickets and ticket_data and ticket_data.get('per_ticket'):
        per_ticket = ticket_data['per_ticket']
        tickets_list = ticket_data.get('tickets_list', sorted(
            tickets, key=lambda t: max(trip.points for trip in t.trips), reverse=True
        ))

        for ti in range(min(len(per_ticket), MAX_TICKETS)):
            base_idx = 929 + ti * 10
            is_done, progress, remaining, path_routes, tval = per_ticket[ti]
            ticket = tickets_list[ti]

            # Best trip endpoints
            best_trip = min(ticket.trips,
                           key=lambda t: ALL_PAIRS_DIST.get(
                               (t.from_station.id, t.to_station.id),
                               ALL_PAIRS_DIST.get((t.to_station.id, t.from_station.id), 99)
                           ))
            state[base_idx + 0] = best_trip.from_station.id / float(NUM_STATIONS)
            state[base_idx + 1] = best_trip.to_station.id / float(NUM_STATIONS)
            state[base_idx + 2] = tval / 15.0
            state[base_idx + 3] = 1.0 if is_done else 0.0
            state[base_idx + 4] = progress
            state[base_idx + 5] = min(remaining, 30.0) / 30.0
            # Number of unclaimed routes still needed on path
            routes_needed = 0
            for ridx in path_routes:
                if ALL_ROUTES[ridx].id not in my_route_ids:
                    routes_needed += 1
            state[base_idx + 6] = routes_needed / 10.0
            # Is critical: only 1 route left to complete
            state[base_idx + 7] = 1.0 if routes_needed == 1 else 0.0
            # Cards available for next route on path
            if path_routes:
                next_route_idx = None
                for ridx in path_routes:
                    if ALL_ROUTES[ridx].id not in my_route_ids:
                        next_route_idx = ridx
                        break
                if next_route_idx is not None:
                    nr = ALL_ROUTES[next_route_idx]
                    rc = ROUTE_COLOR_CARD[next_route_idx]
                    loco = hand_counts.get(Card.LOCOMOTIVE, 0)
                    if rc is not None:
                        avail = hand_counts.get(rc, 0) + loco
                    else:
                        avail = max((hand_counts.get(c, 0) for c in Card
                                     if c != Card.LOCOMOTIVE), default=0) + loco
                    state[base_idx + 8] = min(avail / max(nr.length, 1), 2.0)
            # Opponent blocking: routes on path claimed by opponent
            opp_blocking = 0
            for ridx in path_routes:
                if ALL_ROUTES[ridx].id in opp_route_ids:
                    opp_blocking += 1
            state[base_idx + 9] = opp_blocking / max(len(path_routes), 1)

    return state


# ============================================================================
# Action mask (unchanged)
# ============================================================================

def _count_hand(hand: SortedBag) -> Dict[Card, int]:
    """Build card-count dict from a SortedBag hand (fast, no SortedBag ops)."""
    counts: Dict[Card, int] = {}
    for card in hand:
        counts[card] = counts.get(card, 0) + 1
    return counts


def _can_claim_fast(route: Route, car_count: int, hand_counts: Dict[Card, int]) -> bool:
    """Fast O(1) route claimability check without generating card combos.

    Surface colored:  need length cards of that color
    Surface neutral:  need length cards of any single wagon color
    Tunnel colored:   need length cards total of (color + locomotive)
    Tunnel neutral:   need length cards total of (any single color + locomotive)
    """
    if car_count < route.length:
        return False

    loco_count = hand_counts.get(Card.LOCOMOTIVE, 0)

    if route.level == Level.OVERGROUND:
        if route.color is not None:
            return hand_counts.get(Card.of(route.color), 0) >= route.length
        else:
            for car_card in Card.CARS:
                if hand_counts.get(car_card, 0) >= route.length:
                    return True
            return False
    else:  # UNDERGROUND
        if route.color is not None:
            return hand_counts.get(Card.of(route.color), 0) + loco_count >= route.length
        else:
            for car_card in Card.CARS:
                if hand_counts.get(car_card, 0) + loco_count >= route.length:
                    return True
            # All locomotives
            return loco_count >= route.length


def compute_action_mask(
    game_state: PublicGameState,
    own_state: PlayerState,
    decision_type: str = "main",
    n_offered_tickets: int = 0,
) -> torch.Tensor:
    """Compute a boolean action mask (True = legal action).

    Args:
        game_state: The public game state.
        own_state: The current player's full private state.
        decision_type: "main", "second_draw", or "choose_tickets".
        n_offered_tickets: Number of tickets offered (for choose_tickets mode).

    Returns:
        BoolTensor of shape (ACTION_DIM,).
    """
    mask = torch.zeros(ACTION_DIM, dtype=torch.bool)

    # Ticket selection mode: only allow ticket-keep actions
    if decision_type == "choose_tickets":
        n = min(n_offered_tickets, MAX_OFFERED_TICKETS)
        for i, keep_set in TICKET_KEEP_SETS.items():
            # Only valid if all referenced ticket indices exist
            if max(keep_set) < n:
                mask[ACTION_TICKET_KEEP_BASE + i] = True
        if not mask.any():
            # Safety: at least keep first ticket
            mask[ACTION_TICKET_KEEP_BASE] = True
        return mask

    can_draw = game_state.can_draw_cards()

    if decision_type == "second_draw":
        if can_draw or not game_state.card_state.is_deck_empty:
            if not game_state.card_state.is_deck_empty:
                mask[ACTION_DRAW_DECK] = True
            # Face-up locomotives are forbidden on second draw (count as 2 draws)
            for slot in range(constants.FACE_UP_CARDS_COUNT):
                if game_state.card_state.face_up_card(slot) != Card.LOCOMOTIVE:
                    mask[ACTION_DRAW_SLOT_BASE + slot] = True
        if not mask.any():
            mask[ACTION_DRAW_DECK] = True
        return mask

    # Draw from deck
    if can_draw and not game_state.card_state.is_deck_empty:
        mask[ACTION_DRAW_DECK] = True

    # Draw from face-up slots
    if can_draw:
        for slot in range(constants.FACE_UP_CARDS_COUNT):
            mask[ACTION_DRAW_SLOT_BASE + slot] = True

    # Claim routes — fast check (includes double-route blocking)
    claimed_ids: Set[str] = {r.id for r in game_state.claimed_routes()}
    # Build set of route indices that are blocked by double-route rule
    blocked_indices: Set[int] = set()
    for rid in claimed_ids:
        idx = ROUTE_TO_IDX.get(rid)
        if idx is not None and idx in DOUBLE_ROUTE_PARTNER:
            blocked_indices.add(DOUBLE_ROUTE_PARTNER[idx])

    car_count = own_state.car_count()
    hand_counts = _count_hand(own_state.cards())
    for i, route in enumerate(ALL_ROUTES):
        if route.id in claimed_ids:
            continue
        if i in blocked_indices:
            continue
        if _can_claim_fast(route, car_count, hand_counts):
            mask[ACTION_CLAIM_ROUTE_BASE + i] = True

    # Draw tickets
    if game_state.can_draw_tickets():
        mask[ACTION_DRAW_TICKETS] = True

    # Fallback safety
    if not mask.any():
        mask[ACTION_DRAW_DECK] = True

    return mask
