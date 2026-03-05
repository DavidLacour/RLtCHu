"""GRPO module — VLM player for tCHu."""

def __getattr__(name):
    if name == "VLMPlayer":
        from .vlm_player import VLMPlayer
        return VLMPlayer
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = ["VLMPlayer"]
