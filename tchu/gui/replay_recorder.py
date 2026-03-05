"""Replay recorder - wraps a Player to record all actions for replay/training."""

from __future__ import annotations
import json
import os
import time
from typing import Dict, List, Optional

from ..game.player import Player, TurnKind
from ..game.player_id import PlayerId
from ..game.public_game_state import PublicGameState
from ..game.player_state import PlayerState
from ..game.ticket import Ticket
from ..game.card import Card
from ..game.route import Route
from ..game.sorted_bag import SortedBag


class ReplayRecorder(Player):
    """Wraps a Player and records all decisions to a replay file."""

    def __init__(self, inner: Player, player_label: str = "player"):
        self._inner = inner
        self._label = player_label
        self._events: List[dict] = []
        self._own_id: Optional[PlayerId] = None
        self._turn_number = 0

    def _log(self, event_type: str, data: dict) -> None:
        self._events.append({
            "turn": self._turn_number,
            "player": self._label,
            "player_id": self._own_id.value if self._own_id else None,
            "event": event_type,
            **data,
        })

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self._own_id = own_id
        self._log("init", {"names": {str(k.value): v for k, v in player_names.items()}})
        self._inner.init_players(own_id, player_names)

    def receive_info(self, info: str) -> None:
        self._log("info", {"message": info})
        self._inner.receive_info(info)

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self._log("state", {
            "car_count": own_state.car_count(),
            "card_count": own_state.card_count,
            "ticket_count": own_state.ticket_count,
            "route_count": len(own_state.routes),
            "cards": _bag_to_dict(own_state.cards()),
            "tickets": [str(t) for t in own_state.tickets()],
        })
        self._inner.update_state(new_state, own_state)

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        self._log("initial_tickets_offered", {
            "tickets": [str(t) for t in tickets],
        })
        self._inner.set_initial_ticket_choice(tickets)

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        result = self._inner.choose_initial_tickets()
        self._log("choose_initial_tickets", {
            "kept": [str(t) for t in result],
            "count": len(result),
        })
        return result

    def next_turn(self) -> TurnKind:
        self._turn_number += 1
        result = self._inner.next_turn()
        self._log("next_turn", {"action": result.name})
        return result

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        result = self._inner.choose_tickets(options)
        self._log("choose_tickets", {
            "offered": [str(t) for t in options],
            "kept": [str(t) for t in result],
        })
        return result

    def draw_slot(self) -> int:
        result = self._inner.draw_slot()
        self._log("draw_slot", {"slot": result})
        return result

    def claimed_route(self) -> Route:
        result = self._inner.claimed_route()
        self._log("claimed_route", {
            "route": f"{result.station1.name}-{result.station2.name}",
            "length": result.length,
            "color": result.color.name if result.color else None,
        })
        return result

    def initial_claim_cards(self) -> SortedBag[Card]:
        result = self._inner.initial_claim_cards()
        self._log("initial_claim_cards", {"cards": _bag_to_dict(result)})
        return result

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        result = self._inner.choose_additional_cards(options)
        self._log("choose_additional_cards", {
            "options": [_bag_to_dict(o) for o in options],
            "chosen": _bag_to_dict(result),
        })
        return result

    def save_replay(self, scores: Dict[PlayerId, int], replay_dir: str = "replays") -> str:
        """Save the replay to a JSON file. Returns the file path."""
        os.makedirs(replay_dir, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        scores_str = "_".join(f"P{k.value}={v}" for k, v in scores.items())
        filename = f"replay_{timestamp}_{scores_str}.json"
        filepath = os.path.join(replay_dir, filename)

        replay_data = {
            "timestamp": timestamp,
            "scores": {str(k.value): v for k, v in scores.items()},
            "player_label": self._label,
            "player_id": self._own_id.value if self._own_id else None,
            "total_turns": self._turn_number,
            "events": self._events,
        }

        with open(filepath, "w") as f:
            json.dump(replay_data, f, indent=2)

        print(f"Replay saved: {filepath} ({len(self._events)} events)")
        return filepath

    # Forward any extra attributes to inner player
    def __getattr__(self, name):
        return getattr(self._inner, name)


def _bag_to_dict(bag: SortedBag) -> dict:
    """Convert a SortedBag to a dict of counts."""
    result = {}
    for item in set(bag):
        name = item.name if hasattr(item, 'name') else str(item)
        result[name] = bag.count_of(item)
    return result
