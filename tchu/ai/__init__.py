"""AI agents for tCHu game automation."""

# Lazy imports to avoid pulling in torch/transformers at package level.
# This prevents segfaults when the GUI process imports tchu.ai submodules
# while a training process holds the GPU.


def __getattr__(name):
    if name == "SmolVLMAgent":
        from .smolvlm_agent import SmolVLMAgent
        return SmolVLMAgent
    if name == "AIPlayer":
        from .ai_player import AIPlayer
        return AIPlayer
    if name == "PygameAIPlayer":
        from .ai_player import PygameAIPlayer
        return PygameAIPlayer
    if name in ("grpo", "mcp", "evaluation", "training"):
        import importlib
        return importlib.import_module(f".{name}", __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "SmolVLMAgent",
    "AIPlayer",
    "PygameAIPlayer",
    "grpo",
    "mcp",
    "evaluation",
    "training",
]
