"""PolicyValueNet — small MLP for PPO on tCHu."""

import torch
import torch.nn as nn
from torch.distributions import Categorical
from typing import Tuple

from .state_encoder import STATE_DIM, ACTION_DIM


class PolicyValueNet(nn.Module):
    """3-layer MLP with policy and value heads."""

    def __init__(
        self,
        state_dim: int = STATE_DIM,
        action_dim: int = ACTION_DIM,
        hidden_dim: int = 512,
    ):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.policy_head = nn.Linear(hidden_dim, action_dim)
        self.value_head = nn.Linear(hidden_dim, 1)

        self._init_weights()

    def _init_weights(self):
        for module in self.shared:
            if isinstance(module, nn.Linear):
                nn.init.orthogonal_(module.weight, gain=2**0.5)
                nn.init.zeros_(module.bias)
        nn.init.orthogonal_(self.policy_head.weight, gain=0.01)
        nn.init.zeros_(self.policy_head.bias)
        nn.init.orthogonal_(self.value_head.weight, gain=1.0)
        nn.init.zeros_(self.value_head.bias)

    def forward(
        self, state: torch.Tensor, action_mask: torch.Tensor
    ) -> Tuple[Categorical, torch.Tensor]:
        """Forward pass.

        Args:
            state: (batch, state_dim)
            action_mask: (batch, action_dim) bool, True = legal

        Returns:
            dist: Categorical over legal actions
            value: (batch, 1)
        """
        features = self.shared(state)
        logits = self.policy_head(features)
        logits = logits.masked_fill(~action_mask, float("-inf"))
        dist = Categorical(logits=logits)
        value = self.value_head(features)
        return dist, value

    @torch.no_grad()
    def get_action_and_value(
        self, state: torch.Tensor, action_mask: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """Sample an action and return (action, log_prob, entropy, value)."""
        dist, value = self.forward(state, action_mask)
        action = dist.sample()
        return action, dist.log_prob(action), dist.entropy(), value.squeeze(-1)

    def evaluate_actions(
        self,
        state: torch.Tensor,
        action_mask: torch.Tensor,
        action: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Re-evaluate stored actions for PPO update.

        Returns:
            (log_prob, entropy, value)
        """
        dist, value = self.forward(state, action_mask)
        return dist.log_prob(action), dist.entropy(), value.squeeze(-1)

    def load_state_dict_with_resize(self, state_dict: dict) -> bool:
        """Load a checkpoint, handling dimension mismatches gracefully.

        If the checkpoint has different state_dim or action_dim, the matching
        weights are copied and new dimensions are zero-initialized.

        Returns:
            True if any tensor was resized (dimensions changed).
        """
        current_sd = self.state_dict()
        new_sd = {}
        resized = False
        for key, param in current_sd.items():
            if key in state_dict:
                old_param = state_dict[key]
                if old_param.shape == param.shape:
                    new_sd[key] = old_param
                else:
                    resized = True
                    # Copy overlapping region, keep rest as initialized
                    new_sd[key] = param.clone()
                    slices = tuple(
                        slice(0, min(o, n))
                        for o, n in zip(old_param.shape, param.shape)
                    )
                    new_sd[key][slices] = old_param[slices]
            else:
                new_sd[key] = param
        self.load_state_dict(new_sd, strict=True)
        if resized:
            print("  (model resized: optimizer state skipped)")
        return resized
