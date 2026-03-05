"""VLM-based player that uses trained SmolVLM for decision making."""

import os
import re
import random
import json
from typing import Dict, List, Optional, Tuple

import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText
from peft import PeftModel

from ...game.player import Player, TurnKind
from ...game.player_id import PlayerId
from ...game.public_game_state import PublicGameState
from ...game.player_state import PlayerState
from ...game.ticket import Ticket
from ...game.card import Card
from ...game.route import Route
from ...game.sorted_bag import SortedBag
from ...game import ch_map, constants

from ...mcp.game_server import HeadlessRenderer

# All 88 valid route IDs in the game
ALL_ROUTE_IDS = [
    "AT1_STG_1", "AT2_VAD_1", "BAD_BAL_1", "BAD_OLT_1", "BAD_ZUR_1",
    "BAL_DE1_1", "BAL_DEL_1", "BAL_OLT_1", "BEL_LOC_1", "BEL_LUG_1",
    "BEL_LUG_2", "BEL_WAS_1", "BEL_WAS_2", "BER_FRI_1", "BER_FRI_2",
    "BER_INT_1", "BER_LUC_1", "BER_LUC_2", "BER_NEU_1", "BER_SOL_1",
    "BRI_INT_1", "BRI_IT5_1", "BRI_LOC_1", "BRI_SIO_1", "BRI_WAS_1",
    "BRU_COI_1", "BRU_DAV_1", "BRU_IT2_1", "COI_DAV_1", "COI_SAR_1",
    "COI_WAS_1", "DAV_AT3_1", "DAV_IT1_1", "DAV_SAR_1", "DE2_SCE_1",
    "DE3_KRE_1", "DE4_KRE_1", "DE5_STG_1", "DEL_FR4_1", "DEL_LCF_1",
    "DEL_SOL_1", "FR1_MAR_1", "FR2_GEN_1", "FR3_LCF_1", "FRI_LAU_1",
    "FRI_LAU_2", "GEN_LAU_1", "GEN_LAU_2", "GEN_YVE_1", "INT_LUC_1",
    "IT3_LUG_1", "IT4_LOC_1", "KRE_SCE_1", "KRE_STG_1", "KRE_WIN_1",
    "LAU_MAR_1", "LAU_NEU_1", "LCF_NEU_1", "LCF_YVE_1", "LOC_LUG_1",
    "LUC_OLT_1", "LUC_SCZ_1", "LUC_ZOU_1", "LUC_ZOU_2", "MAR_SIO_1",
    "NEU_SOL_1", "NEU_YVE_1", "OLT_SOL_1", "OLT_ZUR_1", "PFA_SAR_1",
    "PFA_SCZ_1", "PFA_STG_1", "PFA_ZUR_1", "SAR_VAD_1", "SCE_WIN_1",
    "SCE_WIN_2", "SCE_ZUR_1", "SCZ_WAS_1", "SCZ_WAS_2", "SCZ_ZOU_1",
    "SCZ_ZOU_2", "STG_VAD_1", "STG_WIN_1", "STG_ZUR_1", "WIN_ZUR_1",
    "WIN_ZUR_2", "ZOU_ZUR_1", "ZOU_ZUR_2",
]

# Action format - Strict JSON format for VLM actions
ACTION_FORMAT = """You are playing tCHu (Swiss Ticket to Ride). Your goal: maximize points.

GAME RULES:
- Claim routes between cities using matching color cards
- Complete ticket objectives for bonus points
- 8 card colors: BLACK, VIOLET, BLUE, GREEN, YELLOW, ORANGE, RED, WHITE
- LOCOMOTIVE cards are wild (substitute any color)
- Points: 1-car=1pt, 2=2pt, 3=4pt, 4=7pt, 5=10pt, 6=15pt
- Game ends when a player has <=2 cars

Your cards: {cards}
Cars remaining: {cars}
Face-up cards: {face_up}

Output ONE action in strict JSON format:
{{"action": "DRAW_DECK"}}
{{"action": "DRAW_SLOT", "slot": N}} where N is 0-4
{{"action": "CLAIM", "route": "ROUTE_ID"}}
{{"action": "TICKETS"}}

Valid ROUTE_IDs: AT1_STG_1, AT2_VAD_1, BAD_BAL_1, BAD_OLT_1, BAD_ZUR_1, BAL_DE1_1,
BAL_DEL_1, BAL_OLT_1, BEL_LOC_1, BEL_LUG_1, BEL_LUG_2, BEL_WAS_1, BEL_WAS_2,
BER_FRI_1, BER_FRI_2, BER_INT_1, BER_LUC_1, BER_LUC_2, BER_NEU_1, BER_SOL_1,
BRI_INT_1, BRI_IT5_1, BRI_LOC_1, BRI_SIO_1, BRI_WAS_1, BRU_COI_1, BRU_DAV_1,
BRU_IT2_1, COI_DAV_1, COI_SAR_1, COI_WAS_1, DAV_AT3_1, DAV_IT1_1, DAV_SAR_1,
DE2_SCE_1, DE3_KRE_1, DE4_KRE_1, DE5_STG_1, DEL_FR4_1, DEL_LCF_1, DEL_SOL_1,
FR1_MAR_1, FR2_GEN_1, FR3_LCF_1, FRI_LAU_1, FRI_LAU_2, GEN_LAU_1, GEN_LAU_2,
GEN_YVE_1, INT_LUC_1, IT3_LUG_1, IT4_LOC_1, KRE_SCE_1, KRE_STG_1, KRE_WIN_1,
LAU_MAR_1, LAU_NEU_1, LCF_NEU_1, LCF_YVE_1, LOC_LUG_1, LUC_OLT_1, LUC_SCZ_1,
LUC_ZOU_1, LUC_ZOU_2, MAR_SIO_1, NEU_SOL_1, NEU_YVE_1, OLT_SOL_1, OLT_ZUR_1,
PFA_SAR_1, PFA_SCZ_1, PFA_STG_1, PFA_ZUR_1, SAR_VAD_1, SCE_WIN_1, SCE_WIN_2,
SCE_ZUR_1, SCZ_WAS_1, SCZ_WAS_2, SCZ_ZOU_1, SCZ_ZOU_2, STG_VAD_1, STG_WIN_1,
STG_ZUR_1, WIN_ZUR_1, WIN_ZUR_2, ZOU_ZUR_1, ZOU_ZUR_2

Output ONLY the JSON object:"""


MAX_CLAIMABLE_SHOWN = 8  # Limit routes shown to keep prompt short (VRAM)
TICKETS_NUMBER = 14  # Fixed number for TICKETS action (always the same)

# Comprehensive game rules for MCP format prompt
MCP_GAME_RULES = """RULES:
- Colors: BLACK, VIOLET, BLUE, GREEN, YELLOW, ORANGE, RED, WHITE. LOCOMOTIVE is wild.
- Each turn: draw 2 cards OR claim 1 route OR draw tickets (keep ≥1 of 3).
- Drawing face-up LOCOMOTIVE counts as both draws (only 1 card that turn).
- Claim routes with matching color cards. Neutral routes: any single color works.
- Double routes: once one half claimed, other half unavailable to both players.
- Tunnels: 3 cards revealed, each matching color/LOCOMOTIVE = 1 extra card needed. Can abort (keep all cards).
- Complete tickets for bonus points. Failed tickets LOSE those points! Multi-dest: gain max, lose min.
- Points by length: 1→1, 2→2, 3→4, 4→7, 5→10, 6→15.
- Longest trail: +10 pts. Game ends when any player has ≤2 cars. 40 cars each at start."""

# 3-letter station code → full city name (from ch_map.py)
STATION_NAMES = {
    "BAD": "Baden", "BAL": "Bâle", "BEL": "Bellinzone", "BER": "Berne",
    "BRI": "Brigue", "BRU": "Brusio", "COI": "Coire", "DAV": "Davos",
    "DEL": "Delémont", "FRI": "Fribourg", "GEN": "Genève", "INT": "Interlaken",
    "KRE": "Kreuzlingen", "LAU": "Lausanne", "LCF": "La Chaux-de-Fonds",
    "LOC": "Locarno", "LUC": "Lucerne", "LUG": "Lugano", "MAR": "Martigny",
    "NEU": "Neuchâtel", "OLT": "Olten", "PFA": "Pfäffikon", "SAR": "Sargans",
    "SCE": "Schaffhouse", "SCZ": "Schwyz", "SIO": "Sion", "SOL": "Soleure",
    "STG": "Saint-Gall", "VAD": "Vaduz", "WAS": "Wassen", "WIN": "Winterthour",
    "YVE": "Yverdon", "ZOU": "Zoug", "ZUR": "Zürich",
    "DE1": "Allemagne", "DE2": "Allemagne", "DE3": "Allemagne",
    "DE4": "Allemagne", "DE5": "Allemagne",
    "AT1": "Autriche", "AT2": "Autriche", "AT3": "Autriche",
    "IT1": "Italie", "IT2": "Italie", "IT3": "Italie",
    "IT4": "Italie", "IT5": "Italie",
    "FR1": "France", "FR2": "France", "FR3": "France", "FR4": "France",
}


def route_id_to_cities(route_id: str) -> str:
    """Convert route ID like 'BER_FRI_1' to 'Berne-Fribourg'.

    Returns the original route_id if parsing fails.
    """
    parts = route_id.split("_")
    if len(parts) >= 3:
        s1 = STATION_NAMES.get(parts[0], parts[0])
        s2 = STATION_NAMES.get(parts[1], parts[1])
        return f"{s1}-{s2}"
    return route_id


def build_action_prompt(
    cards: dict,
    cars: int,
    face_up: list,
    claimable_routes: list = None,
    can_draw_cards: bool = True,
    can_draw_tickets: bool = True,
) -> tuple:
    """Build a unified action prompt with numbered actions (action masking).

    Returns (prompt_text, action_map) where action_map maps "0","1",... to
    (action_type, params) tuples. The model just outputs a number.

    Layout uses stable numbering so the model can learn consistent patterns:
      0: DRAW_DECK (when available)
      1-5: DRAW_SLOT 0-4 (when cards available)
      6-13: CLAIM routes (variable, up to MAX_CLAIMABLE_SHOWN)
      14: TICKETS (always fixed at TICKETS_NUMBER when available)

    This should be used by both SFT training and RL inference to ensure
    consistent prompts. Kept compact to minimize token count / VRAM.
    """
    action_map = {}
    idx = 0

    lines = [f"Cards: {cards} | Cars: {cars} | Face-up: {face_up}"]
    lines.append("Pick action number:")

    if can_draw_cards:
        action_map[str(idx)] = ("DRAW_DECK", {})
        lines.append(f"{idx}: DRAW_DECK")
        idx += 1
        for i, card in enumerate(face_up):
            action_map[str(idx)] = ("DRAW_SLOT", {"slot": i})
            lines.append(f"{idx}: DRAW_SLOT {i} ({card})")
            idx += 1

    if claimable_routes:
        for item in claimable_routes[:MAX_CLAIMABLE_SHOWN]:
            rid = item["id"] if isinstance(item, dict) else item
            action_map[str(idx)] = ("CLAIM", {"route": rid})
            lines.append(f"{idx}: CLAIM {rid}")
            idx += 1

    if can_draw_tickets:
        action_map[str(TICKETS_NUMBER)] = ("TICKETS", {})
        lines.append(f"{TICKETS_NUMBER}: TICKETS")

    lines.append("Output ONLY the number:")
    return "\n".join(lines), action_map


def build_mcp_prompt(
    cards: dict,
    cars: int,
    face_up: list,
    claimable_routes: list = None,
    can_draw_cards: bool = True,
    can_draw_tickets: bool = True,
    tickets: list = None,
    opponent_info: dict = None,
    score: int = 0,
    deck_size: int = None,
    include_rules: bool = False,
) -> str:
    """Build a compact prompt for MCP tool-call output.

    Kept short to fit in GPU memory with VLM. The screenshot already shows
    the game board, cards, routes, tickets visually. The text just lists
    available tool calls and minimal state not visible in the image.

    If include_rules=True, prepend full game rules (for distillation training).
    """
    lines = []

    if include_rules:
        lines.append(MCP_GAME_RULES)
        lines.append("")

    # Compact state (supplement what's visible in screenshot)
    parts = [f"Score:{score}", f"Cars:{cars}"]
    if opponent_info:
        parts.append(f"Opp:{opponent_info.get('cars','?')}cars/{opponent_info.get('cards','?')}cards")
    if deck_size is not None:
        parts.append(f"Deck:{deck_size}")
    lines.append(" ".join(parts))

    # Tickets with completion
    if tickets:
        t_parts = []
        for t in tickets:
            if isinstance(t, dict):
                text = t.get("text", "?")
                done = t.get("completed")
            else:
                text = str(t)
                done = None
            status = "OK" if done is True else ("NO" if done is False else "?")
            t_parts.append(f"{text}[{status}]")
        lines.append("Tickets: " + ", ".join(t_parts))

    # Available actions
    lines.append("Actions:")
    if can_draw_cards:
        lines.append("draw_card(slot=-1)")
        for i, card in enumerate(face_up):
            lines.append(f"draw_card(slot={i})")
    if claimable_routes:
        for item in claimable_routes[:MAX_CLAIMABLE_SHOWN]:
            rid = item["id"] if isinstance(item, dict) else item
            lines.append(f'claim_route(route_id="{rid}")')
    if can_draw_tickets:
        lines.append("draw_tickets()")

    lines.append("Output ONLY the tool call:")
    return "\n".join(lines)


def parse_mcp_tool_call(text: str) -> Tuple[Optional[TurnKind], Optional[dict]]:
    """Parse an MCP tool-call string into a game action.

    Handles:
      draw_card(slot=-1)                  -> (DRAW_CARDS, {"slot": -1})
      draw_card(slot=3)                   -> (DRAW_CARDS, {"slot": 3})
      claim_route(route_id="BER_FRI_1")   -> (CLAIM_ROUTE, {"route_id": "BER_FRI_1"})
      draw_tickets()                      -> (DRAW_TICKETS, {})
    """
    if not text:
        return None, None

    text = text.strip()

    # draw_card(slot=N)
    m = re.match(r'draw_card\s*\(\s*slot\s*=\s*(-?\d+)\s*\)', text)
    if m:
        slot = int(m.group(1))
        if slot == -1:
            return TurnKind.DRAW_CARDS, {"slot": constants.DECK_SLOT}
        elif 0 <= slot <= 4:
            return TurnKind.DRAW_CARDS, {"slot": slot}
        return None, None

    # claim_route(route_id="ROUTE_ID")
    m = re.match(r'claim_route\s*\(\s*route_id\s*=\s*["\']([A-Z0-9_]+)["\']\s*\)', text)
    if m:
        route_id = m.group(1)
        return TurnKind.CLAIM_ROUTE, {"route_id": route_id}

    # draw_tickets()
    m = re.match(r'draw_tickets\s*\(\s*\)', text)
    if m:
        return TurnKind.DRAW_TICKETS, {}

    return None, None


class VLMPlayer(Player):
    """
    A player that uses a trained VLM to make decisions.

    This is the true test of whether the model learned to play.
    """

    def __init__(
        self,
        model_path: str,
        device: str = "cuda",
        screen_size: Tuple[int, int] = (640, 410),  # Match training resolution
        fallback_to_heuristic: bool = True,
        temperature: float = 0.1,
        verbose: bool = False,
    ):
        self.model_path = model_path
        self.device = device
        self.screen_size = screen_size
        self.fallback_to_heuristic = fallback_to_heuristic
        self.temperature = temperature
        self.verbose = verbose

        # Load model and processor
        self.processor = None
        self.model = None
        self._load_model()

        # Game state
        self.own_id: Optional[PlayerId] = None
        self.game_state: Optional[PublicGameState] = None
        self.own_state: Optional[PlayerState] = None
        self.initial_tickets: Optional[SortedBag[Ticket]] = None
        self._last_route: Optional[Route] = None
        self.rng = random.Random()

        # Rendering — lazy HeadlessRenderer (initialized on first use to avoid
        # overwriting SDL_VIDEODRIVER when GraphicalPlayer needs real display)
        self.renderer: Optional[HeadlessRenderer] = None
        self._player_names: Dict[PlayerId, str] = {}
        self._messages: List[str] = []

        # Stats
        self.vlm_decisions = 0
        self.fallback_decisions = 0
        self.invalid_outputs = 0
        self.parse_failures = 0  # unparseable VLM output
        self.illegal_actions = 0  # parsed but not legal in game state
        self.action_counts = {"DRAW": 0, "CLAIM": 0, "TICKETS": 0}

        # Trajectory collection for RL
        self.collect_trajectories = False
        self.trajectory_steps = []
        self._last_screenshot = None
        self._last_prompt = None

    def _load_model(self):
        """Load the trained VLM (base model + PEFT adapter).

        Uses 4-bit NF4 quantization to match training conditions and fit in 8GB VRAM.
        """
        print(f"Loading VLM from {self.model_path}...")

        # Load processor from adapter path
        self.processor = AutoProcessor.from_pretrained(
            self.model_path,
            trust_remote_code=True,
        )

        # Check if this is a PEFT adapter by looking for adapter_config.json
        adapter_config_path = os.path.join(self.model_path, "adapter_config.json")
        if os.path.exists(adapter_config_path):
            with open(adapter_config_path) as f:
                adapter_config = json.load(f)
            base_model_id = adapter_config.get("base_model_name_or_path", "Qwen/Qwen3-VL-2B-Instruct")

            # 4-bit quantization to match training setup
            from transformers import BitsAndBytesConfig
            bnb_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
            )

            print(f"Loading base model: {base_model_id} (4-bit NF4)")
            base_model = AutoModelForImageTextToText.from_pretrained(
                base_model_id,
                quantization_config=bnb_config,
                device_map={"": 0},
                trust_remote_code=True,
            )

            print(f"Loading PEFT adapter from: {self.model_path}")
            self.model = PeftModel.from_pretrained(base_model, self.model_path)
        else:
            # Fallback: load as full model
            self.model = AutoModelForImageTextToText.from_pretrained(
                self.model_path,
                torch_dtype=torch.bfloat16,
                trust_remote_code=True,
            ).to(self.device)

        self.model.eval()
        print(f"VLM loaded on {self.device}")

    def _capture_screenshot(self) -> Optional[Image.Image]:
        """Capture current game state using HeadlessRenderer (matches training)."""
        if self.game_state is None or self.own_state is None:
            return None

        try:
            if self.renderer is None:
                self.renderer = HeadlessRenderer()
            import io as _io
            png_bytes = self.renderer.render(
                self.game_state, self.own_state, self.own_id,
                self._player_names,
                list(self.own_state.tickets()),
                self._messages,
            )
            img = Image.open(_io.BytesIO(png_bytes)).convert("RGB")
            # Resize to training resolution
            if img.size != self.screen_size:
                img = img.resize(self.screen_size, Image.Resampling.LANCZOS)
            return img
        except Exception as e:
            print(f"Screenshot error: {e}")
            return None

    def _get_vlm_action(self) -> Optional[str]:
        """Get action from VLM given current screenshot."""
        screenshot = self._capture_screenshot()
        if screenshot is None:
            return None

        # Build prompt in MCP tool-call format (matching training)
        card_counts = {}
        for card in self.own_state.cards():
            card_counts[card.name] = card_counts.get(card.name, 0) + 1

        face_up = []
        for slot in constants.FACE_UP_CARD_SLOTS:
            card = self.game_state.card_state.face_up_card(slot)
            face_up.append(card.name)

        claimable = self._get_claimable_routes()
        claimable_list = [{"id": r.id} for r in claimable]

        prompt = build_mcp_prompt(
            cards=card_counts,
            cars=self.own_state.car_count(),
            face_up=face_up,
            claimable_routes=claimable_list,
            can_draw_cards=self.game_state.can_draw_cards(),
            can_draw_tickets=self.game_state.can_draw_tickets(),
        )

        # Save for trajectory collection
        if self.collect_trajectories:
            self._last_screenshot = screenshot
            self._last_prompt = prompt

        # Process input
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": screenshot},
                    {"type": "text", "text": prompt},
                ]
            }
        ]

        text = self.processor.apply_chat_template(messages, add_generation_prompt=True)
        inputs = self.processor(
            text=[text],
            images=[screenshot],
            return_tensors="pt",
        ).to(self.device)

        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=20,
                do_sample=self.temperature > 0,
                temperature=self.temperature if self.temperature > 0 else None,
                pad_token_id=self.processor.tokenizer.pad_token_id,
            )

        # Decode
        generated = outputs[0][inputs['input_ids'].shape[1]:]
        action_text = self.processor.decode(generated, skip_special_tokens=True).strip()

        if self.verbose:
            print(f"VLM output: {action_text}")

        return action_text

    def _parse_action(self, action_text: str) -> Tuple[Optional[TurnKind], Optional[dict]]:
        """
        Parse VLM output to game action. Tries multiple formats:

        1. MCP tool calls: draw_card(slot=2), claim_route(route_id="X"), draw_tickets()
        2. JSON: {"action": "DRAW_DECK"}, {"action": "CLAIM", "route": "X"}
        3. Legacy text: DRAW_DECK, DRAW_1, CLAIM:ROUTE_ID, TICKETS
        """
        if not action_text:
            return None, None

        # Try MCP tool-call format first (distillation target)
        result = parse_mcp_tool_call(action_text)
        if result[0] is not None:
            return result

        # Try JSON parsing (legacy format)
        result = self._parse_json_action(action_text)
        if result[0] is not None:
            return result

        # Fallback to legacy text format for backward compatibility
        return self._parse_legacy_action(action_text)

    def _parse_json_action(self, action_text: str) -> Tuple[Optional[TurnKind], Optional[dict]]:
        """Parse JSON format action."""
        try:
            # Find JSON object
            action_text = action_text.strip()
            start = action_text.find('{')
            end = action_text.rfind('}')

            if start == -1 or end == -1:
                return None, None

            json_str = action_text[start:end+1]
            data = json.loads(json_str)

            if "action" not in data:
                return None, None

            action = data["action"].upper() if isinstance(data["action"], str) else str(data["action"])

            if action == "DRAW_DECK":
                return TurnKind.DRAW_CARDS, {"slot": constants.DECK_SLOT}

            elif action == "DRAW_SLOT":
                slot = data.get("slot")
                if slot is not None and isinstance(slot, int) and slot in constants.FACE_UP_CARD_SLOTS:
                    return TurnKind.DRAW_CARDS, {"slot": slot}
                return None, None

            elif action == "CLAIM":
                route_id = data.get("route")
                if route_id:
                    return TurnKind.CLAIM_ROUTE, {"route_id": str(route_id)}
                return None, None

            elif action == "TICKETS":
                return TurnKind.DRAW_TICKETS, {}

        except (json.JSONDecodeError, KeyError, TypeError):
            pass

        return None, None

    def _parse_legacy_action(self, action_text: str) -> Tuple[Optional[TurnKind], Optional[dict]]:
        """Parse legacy text format actions for backward compatibility."""
        if not action_text:
            return None, None

        action_text = action_text.upper().strip()

        # Draw from deck
        if action_text == "DRAW_DECK":
            return TurnKind.DRAW_CARDS, {"slot": constants.DECK_SLOT}

        # Draw face-up card (DRAW_0 through DRAW_4)
        if action_text.startswith("DRAW_") and len(action_text) == 6:
            try:
                slot = int(action_text[5])
                if slot in constants.FACE_UP_CARD_SLOTS:
                    return TurnKind.DRAW_CARDS, {"slot": slot}
            except ValueError:
                pass

        # Claim route (CLAIM:ROUTE_ID or CLAIM ROUTE_ID)
        if action_text.startswith("CLAIM"):
            parts = action_text.replace(":", " ").split()
            if len(parts) >= 2:
                route_id = parts[1]
                return TurnKind.CLAIM_ROUTE, {"route_id": route_id}

        # Draw tickets
        if "TICKET" in action_text:
            return TurnKind.DRAW_TICKETS, {}

        return None, None

    def _get_claimable_routes(self) -> List[Route]:
        """Get routes the player can claim."""
        if not self.own_state:
            return []

        claimable = []
        claimed_ids = {r.id for r in self.game_state.claimed_routes()}

        for route in ch_map.routes():
            if route.id in claimed_ids:
                continue
            if self.own_state.can_claim_route(route):
                claimable.append(route)

        return claimable

    def _heuristic_action(self) -> TurnKind:
        """Fallback heuristic strategy."""
        claimable = self._get_claimable_routes()

        if claimable and self.own_state.card_count > 8:
            claimable.sort(key=lambda r: r.length, reverse=True)
            return TurnKind.CLAIM_ROUTE

        if self.game_state.can_draw_cards():
            return TurnKind.DRAW_CARDS

        if claimable:
            return TurnKind.CLAIM_ROUTE

        if self.game_state.can_draw_tickets():
            return TurnKind.DRAW_TICKETS

        return TurnKind.DRAW_CARDS

    # Player interface methods

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self.own_id = own_id
        self._player_names = player_names
        self._messages = []
        self.vlm_decisions = 0
        self.fallback_decisions = 0
        self.invalid_outputs = 0
        self.parse_failures = 0
        self.illegal_actions = 0
        self.action_counts = {"DRAW": 0, "CLAIM": 0, "TICKETS": 0}

    def receive_info(self, info: str) -> None:
        self._messages.append(info)
        if len(self._messages) > 100:
            self._messages = self._messages[-50:]

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self.game_state = new_state
        self.own_state = own_state

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        self.initial_tickets = tickets

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        # Keep 3 tickets (same as training)
        tickets = list(self.initial_tickets)
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:3])

    def next_turn(self) -> TurnKind:
        """Main decision point - use VLM to decide."""
        # Try to get VLM action
        action_text = self._get_vlm_action()
        turn_kind, params = self._parse_action(action_text)

        if turn_kind is not None:
            # Validate the action is legal
            if turn_kind == TurnKind.CLAIM_ROUTE:
                route_id = params.get("route_id")
                claimable = self._get_claimable_routes()
                claimable_ids = {r.id for r in claimable}

                if route_id in claimable_ids:
                    # Store route for claim
                    for route in claimable:
                        if route.id == route_id:
                            self._last_route = route
                            break
                    self.vlm_decisions += 1
                    self.action_counts["CLAIM"] += 1
                    if self.verbose:
                        print(f"VLM: CLAIM {route_id}")
                    # Save trajectory step
                    if self.collect_trajectories and self._last_screenshot is not None:
                        self.trajectory_steps.append({
                            "image": self._last_screenshot,
                            "prompt": self._last_prompt,
                            "action": action_text,
                        })
                    return turn_kind
                else:
                    if self.verbose:
                        print(f"VLM invalid route: {route_id}")
                    self.invalid_outputs += 1
                    self.illegal_actions += 1

            elif turn_kind == TurnKind.DRAW_CARDS:
                if self.game_state.can_draw_cards():
                    self._vlm_draw_slot = params.get("slot", constants.DECK_SLOT)
                    self.vlm_decisions += 1
                    self.action_counts["DRAW"] += 1
                    if self.verbose:
                        print(f"VLM: DRAW slot {self._vlm_draw_slot}")
                    # Save trajectory step
                    if self.collect_trajectories and self._last_screenshot is not None:
                        self.trajectory_steps.append({
                            "image": self._last_screenshot,
                            "prompt": self._last_prompt,
                            "action": action_text,
                        })
                    return turn_kind
                else:
                    self.invalid_outputs += 1
                    self.illegal_actions += 1

            elif turn_kind == TurnKind.DRAW_TICKETS:
                if self.game_state.can_draw_tickets():
                    self.vlm_decisions += 1
                    self.action_counts["TICKETS"] += 1
                    if self.verbose:
                        print("VLM: TICKETS")
                    # Save trajectory step
                    if self.collect_trajectories and self._last_screenshot is not None:
                        self.trajectory_steps.append({
                            "image": self._last_screenshot,
                            "prompt": self._last_prompt,
                            "action": action_text,
                        })
                    return turn_kind
                else:
                    self.invalid_outputs += 1
                    self.illegal_actions += 1
        else:
            if action_text:
                self.invalid_outputs += 1
                self.parse_failures += 1
                if self.verbose:
                    print(f"VLM unparseable: {action_text}")

        # Fallback to heuristic
        if self.fallback_to_heuristic:
            self.fallback_decisions += 1
            turn = self._heuristic_action()
            if self.verbose:
                print(f"Fallback: {turn.name}")

            if turn == TurnKind.CLAIM_ROUTE:
                claimable = self._get_claimable_routes()
                if claimable:
                    claimable.sort(key=lambda r: r.length, reverse=True)
                    self._last_route = claimable[0]

            return turn

        # Default to draw cards
        return TurnKind.DRAW_CARDS

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        tickets = list(options)
        keep_count = self.rng.randint(1, len(tickets))
        self.rng.shuffle(tickets)
        return SortedBag.from_iterable(tickets[:keep_count])

    def draw_slot(self) -> int:
        # Use VLM's choice if available
        if hasattr(self, '_vlm_draw_slot'):
            slot = self._vlm_draw_slot
            del self._vlm_draw_slot
            return slot

        # Fallback: prefer locomotives
        for slot in constants.FACE_UP_CARD_SLOTS:
            card = self.game_state.card_state.face_up_card(slot)
            if card == Card.LOCOMOTIVE:
                return slot

        return self.rng.choice([constants.DECK_SLOT] + list(constants.FACE_UP_CARD_SLOTS))

    def claimed_route(self) -> Route:
        if self._last_route:
            return self._last_route

        # Fallback
        claimable = self._get_claimable_routes()
        claimable.sort(key=lambda r: r.length, reverse=True)
        self._last_route = claimable[0]
        return self._last_route

    def initial_claim_cards(self) -> SortedBag[Card]:
        if not self._last_route:
            return SortedBag()
        options = self.own_state.possible_claim_cards(self._last_route)
        if not options:
            return SortedBag()
        options.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
        return options[0]

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        if options:
            options.sort(key=lambda bag: bag.count_of(Card.LOCOMOTIVE))
            return options[0]
        return SortedBag()

    def get_stats(self) -> dict:
        """Return decision statistics including parse/legality tracking."""
        total = self.vlm_decisions + self.fallback_decisions
        total_attempts = self.vlm_decisions + self.parse_failures + self.illegal_actions
        return {
            "vlm_decisions": self.vlm_decisions,
            "fallback_decisions": self.fallback_decisions,
            "invalid_outputs": self.invalid_outputs,
            "parse_failures": self.parse_failures,
            "illegal_actions": self.illegal_actions,
            "action_counts": dict(self.action_counts),
            "vlm_rate": self.vlm_decisions / total if total > 0 else 0,
            "parse_rate": (total_attempts - self.parse_failures) / total_attempts if total_attempts > 0 else 0,
            "legal_rate": self.vlm_decisions / total_attempts if total_attempts > 0 else 0,
        }

    def cleanup(self):
        """Clean up resources."""
        self.renderer = None


