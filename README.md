# tCHuPy - Swiss Ticket to Ride with AI

A Python implementation of **tCHu** (Swiss Ticket to Ride) with two AI opponents: an **MLP policy network** trained via behavioral cloning, and a **Qwen3-VL-2B vision-language model** that plays from screenshots.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Play (opens GUI with opponent menu)
python -m tchu.gui

# Play against the MLP (BC Round 4, runs on CPU)
python -m tchu.gui --opponent=mlp

# Play against Qwen VLM (requires GPU with ~4GB VRAM)
python -m tchu.gui --opponent=qwen
```

## AI Opponents

### MLP (Behavioral Cloning Round 4)

A 512-hidden-unit MLP trained to imitate a ticket-farming expert via behavioral cloning. At inference time, it uses ticket-aware logit boosting to prioritize routes that help complete destination tickets. Runs on CPU.

- **Checkpoint**: `models/rl_bc_ppo/checkpoint_bc_round4.pt`
- **Input**: 461-dim state vector (cards, routes, tickets, opponent info)
- **Output**: 95 discrete actions (draw card, claim route, draw tickets)

### Qwen VLM (Vision-Language Model)

A Qwen3-VL-2B model finetuned with LoRA to play tCHu from game screenshots. The model sees a 640x410 screenshot of the game board and outputs a tool-call action (e.g., `draw_card(slot=2)` or `claim_route(route_id="BER_LUC_1")`). Requires a GPU with ~4GB VRAM.

- **Base model**: [Qwen/Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct)
- **LoRA adapter**: `models/distilled_bc4_vlm/checkpoint-distilled/`
- **Training**: 1 epoch SFT on 3,864 decision points from MLP self-play (loss: 1.26 -> 0.63)
- **Quantization**: 4-bit NF4 via bitsandbytes

To use the Qwen opponent, download the LoRA adapter from Hugging Face:

```bash
# Option 1: Clone the adapter repo
git clone https://huggingface.co/DavidLacour/tchu-qwen3-vl-2b-lora models/distilled_bc4_vlm/checkpoint-distilled

# Option 2: Or use huggingface_hub
python -c "from huggingface_hub import snapshot_download; snapshot_download('DavidLacour/tchu-qwen3-vl-2b-lora', local_dir='models/distilled_bc4_vlm/checkpoint-distilled')"
```

## Game Rules

### Overview

tCHu is inspired by the Swiss version of *Aventuriers du Rail* (Ticket to Ride). Two players compete to build railway networks by claiming routes between cities and completing destination tickets. The game ends when a player runs low on wagons, and the highest score wins.

### The Map

The game is played on a map of Switzerland with **51 stations**:
- **34 Swiss cities**: Berne, Zurich, Lausanne, Geneva, Basel, Lucerne, etc.
- **17 neighboring stations**: 5 in Germany, 3 in Austria, 5 in Italy, 4 in France

Stations are connected by **88 routes** of varying lengths (1-6 segments).

### Cards

There are **110 cards** in the deck:
- **96 wagon cards** in 8 colors (12 each): Black, Violet, Blue, Green, Yellow, Orange, Red, White
- **14 locomotive cards**: Wild cards that can substitute for any color

At all times, **5 cards** are face-up on the board. Players can draw from these or from the top of the deck.

### Routes

Each route connects two stations and has:
- **Length**: 1 to 6 segments (determines the cards needed and points earned)
- **Color**: One of the 8 colors, or **Neutral** (can be claimed with any single color)
- **Level**: **Surface** (normal) or **Tunnel** (risky, shown with dashed outline)
- **Multiplicity**: Some station pairs have **double routes** (two parallel routes). Once one player claims a route between two stations, the opponent cannot claim ANY route between those same stations.

**Claiming a surface route**: Play cards matching the route's length and color. Locomotives can substitute for any color. For neutral routes, any single color works (plus locomotives).

**Claiming a tunnel**: Same as surface, but after placing cards, 3 additional cards are drawn from the deck. For each drawn card that matches your played color or is a locomotive, you must play one extra card. If you can't or won't, the attempt fails and all cards are returned.

**Route points** (earned immediately when claimed):

| Length | Points |
|--------|--------|
| 1 | 1 |
| 2 | 2 |
| 3 | 4 |
| 4 | 7 |
| 5 | 10 |
| 6 | 15 |

### Tickets

There are **46 destination tickets** of three types:

1. **City-to-City** (34 tickets): Connect two Swiss cities for a fixed point value (e.g., "Lausanne - Saint-Gall (13)")
2. **City-to-Country** (4 tickets): Connect a city to any station in a neighboring country (e.g., "Berne - {Germany (6), Austria (11), France (5), Italy (8)}")
3. **Country-to-Country** (8 tickets): Connect two neighboring countries (e.g., "France - {Germany (5), Austria (14), Italy (11)}")

At game end:
- **Completed tickets** (stations connected by your routes): You **earn** the ticket's points
- **Incomplete tickets**: You **lose** the ticket's points

### Turn Structure

**Game Setup**:
1. Each player receives **40 wagons**, **4 cards**, and **5 tickets**
2. Each player must keep at least **3 tickets** (discard up to 2)

**On Each Turn**, a player must do exactly **one** of:

1. **Draw Cards**: Draw 2 cards, each from the 5 face-up cards or the deck. (If a face-up card is taken, it's immediately replaced from the deck.)

2. **Claim a Route**: Play the required cards to claim an unclaimed route. Place your wagons on it and earn points. Used cards go to the discard pile.

3. **Draw Tickets**: Draw 3 tickets from the ticket pile. Keep at least 1, discard the rest permanently.

### Game End

When a player finishes their turn with **2 or fewer wagons** remaining, each player (including the triggering player) plays **one final turn**. Then scoring occurs.

### Final Scoring

Total score = **Route points** + **Ticket points** + **Longest trail bonus**

- **Route points**: Sum of points from all claimed routes (earned during the game)
- **Ticket points**: Positive for completed tickets, negative for incomplete ones
- **Longest trail bonus**: **+10 points** to the player with the longest continuous trail (sequence of distinct connected routes). If tied, both players get the bonus.

The player with the highest total score wins. In case of a tie, both players are co-winners.

## How to Play (GUI)

- **Click on a route** on the map to claim it
- **Click on face-up cards** or the **deck** to draw cards
- **Click on the ticket gauge** to draw new tickets
- **Arrow keys + Enter** to navigate selection dialogs
- **Escape** to abandon a tunnel claim attempt

## Project Structure

```
tchu/
  game/          # Core game engine (pure Python, synchronous)
  gui/           # Pygame GUI (1280x820)
  ai/
    rl/          # MLP model, RL player, state encoder
    grpo/        # Qwen VLM player
    strategic_player.py
  mcp/           # Headless renderer for VLM screenshots

models/
  rl_bc_ppo/checkpoint_bc_round4.pt          # MLP checkpoint (3.3 MB)
  distilled_bc4_vlm/checkpoint-distilled/    # Qwen LoRA adapter (67 MB, download separately)

resources/       # GUI assets (map, card sprites)
tests/           # Game engine test suite
```

## Requirements

- Python 3.10+
- pygame (GUI)
- torch (AI opponents)
- transformers, peft, bitsandbytes (Qwen VLM only)

```bash
pip install -r requirements.txt

# For Qwen VLM support:
pip install transformers peft bitsandbytes accelerate
```

## Tests

```bash
python -m pytest tests/ -v
```

## License

MIT
