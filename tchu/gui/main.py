"""Main entry point for the tCHu Pygame GUI."""

from __future__ import annotations
import argparse
import os
import random
import sys
from typing import Dict, List, Optional


from ..game.player import Player, TurnKind
from ..game.player_id import PlayerId
from ..game.public_game_state import PublicGameState
from ..game.player_state import PlayerState
from ..game.ticket import Ticket
from ..game.card import Card
from ..game.route import Route
from ..game.sorted_bag import SortedBag
from ..game.game import Game
from ..game import ch_map, constants


# ============================================================================
# Opponent selection menu
# ============================================================================

OPPONENT_OPTIONS = [
    ("MLP (BC Round 4)", "MLP policy network trained via behavioral cloning"),
    ("Qwen VLM", "Qwen3-VL-2B vision-language model (needs GPU)"),
]


def _show_opponent_menu() -> str:
    """Show a terminal menu to select the opponent. Returns opponent key.

    Uses a text menu instead of pygame to avoid a segfault caused by
    pygame.quit() → torch/transformers import → pygame reinit on NVIDIA drivers.
    """
    keys = ["mlp", "qwen"]
    print("\ntCHu - Choose Your Opponent")
    print("-" * 40)
    for i, (label, desc) in enumerate(OPPONENT_OPTIONS):
        print(f"  [{i + 1}] {label}")
        print(f"      {desc}")
    print("-" * 40)

    while True:
        try:
            choice = input("\nEnter choice (1 or 2): ").strip()
            if choice in ("1", "2"):
                return keys[int(choice) - 1]
            print("Please enter 1 or 2.")
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)


def _create_opponent(key: str, rng: random.Random) -> tuple:
    """Create opponent player and name from menu key. Returns (player, name)."""
    if key == "mlp":
        import torch
        from ..ai.rl.model import PolicyValueNet
        from ..ai.rl.state_encoder import STATE_DIM, ACTION_DIM

        ckpt_path = "models/rl_bc_ppo/checkpoint_bc_round4.pt"
        if not os.path.exists(ckpt_path):
            print(f"Checkpoint not found: {ckpt_path}")
            sys.exit(1)

        ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        model = PolicyValueNet(STATE_DIM, ACTION_DIM, hidden_dim=512)
        sd = ckpt.get("model_state_dict", ckpt)
        model.load_state_dict(sd)
        model.eval()

        # Use hybrid player with ticket-aware boosting
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        from eval_hybrid import TicketHybridPlayer
        print(f"Loaded MLP (BC Round 4) from {ckpt_path}")
        return TicketHybridPlayer(
            model, "cpu", boost_weight=80,
            deterministic=False, use_synergy_tickets=False,
        ), "MLP AI"

    elif key == "qwen":
        from ..ai.grpo.vlm_player import VLMPlayer

        candidates = [
            "models/distilled_bc4_vlm/checkpoint-distilled",
            "models/distilled_vlm/checkpoint-distilled",
        ]
        model_path = None
        for c in candidates:
            if os.path.exists(c):
                model_path = c
                break

        if model_path is None:
            default_path = candidates[0]
            print(f"No Qwen VLM checkpoint found locally. Downloading from HuggingFace...")
            try:
                from huggingface_hub import snapshot_download
                os.makedirs(os.path.dirname(default_path), exist_ok=True)
                snapshot_download(
                    "DavidLacour/tchu-qwen3-vl-2b-lora",
                    local_dir=default_path,
                )
                model_path = default_path
                print(f"Downloaded to {model_path}")
            except Exception as e:
                print(f"Failed to download: {e}")
                print("Install huggingface_hub: pip install huggingface_hub")
                sys.exit(1)

        print(f"Loading Qwen VLM from {model_path}...")
        player = VLMPlayer(model_path=model_path)
        return player, "Qwen VLM"

    print(f"Unknown opponent: {key}")
    sys.exit(1)


# ============================================================================
# Game
# ============================================================================

def play_local_game(seed: int = 42, opponent_key: Optional[str] = None) -> None:
    """Play a local game with one graphical player and one AI."""
    from .graphical_player import GraphicalPlayer
    from .replay_recorder import ReplayRecorder

    rng = random.Random(seed)

    if opponent_key is None:
        opponent_key = _show_opponent_menu()

    ai_player, ai_name = _create_opponent(opponent_key, rng)

    human_player = GraphicalPlayer()

    human_recorder = ReplayRecorder(human_player, "human")
    ai_recorder = ReplayRecorder(ai_player, ai_name)

    players = {
        PlayerId.PLAYER_1: human_recorder,
        PlayerId.PLAYER_2: ai_recorder,
    }
    player_names = {
        PlayerId.PLAYER_1: "You",
        PlayerId.PLAYER_2: ai_name,
    }

    tickets = SortedBag.from_iterable(ch_map.tickets())

    try:
        scores = Game.play(players, player_names, tickets, rng)

        print(f"\nGame Over!")
        print(f"  You: {scores[PlayerId.PLAYER_1]} points")
        print(f"  {ai_name}: {scores[PlayerId.PLAYER_2]} points")

        if scores[PlayerId.PLAYER_1] > scores[PlayerId.PLAYER_2]:
            print("Congratulations, you won!")
        elif scores[PlayerId.PLAYER_2] > scores[PlayerId.PLAYER_1]:
            print(f"{ai_name} wins!")
        else:
            print("It's a tie!")

        human_recorder.save_replay(scores)
        ai_recorder.save_replay(scores)

        human_player.run_event_loop()

    except SystemExit:
        print("Game window closed")
        try:
            partial_scores = {PlayerId.PLAYER_1: 0, PlayerId.PLAYER_2: 0}
            human_recorder.save_replay(partial_scores, "replays/partial")
            ai_recorder.save_replay(partial_scores, "replays/partial")
        except Exception:
            pass


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="tCHu - Swiss Ticket to Ride")
    parser.add_argument(
        "--opponent",
        choices=["mlp", "qwen"],
        default=None,
        help="Opponent type (skips menu)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility (random if not set)",
    )

    args = parser.parse_args()
    seed = args.seed if args.seed is not None else random.randint(0, 2**31)

    play_local_game(seed, args.opponent)


if __name__ == "__main__":
    main()
