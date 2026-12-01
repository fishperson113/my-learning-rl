"""Batched latent rollouts for one real decision at a time."""

from dataclasses import dataclass

import numpy as np
import torch


@dataclass(frozen=True)
class PlanningSettings:
    horizon: int = 3
    candidates: int = 8
    gamma: float = 0.99

    def __post_init__(self):
        if (type(self.horizon) is not int or self.horizon < 1
                or type(self.candidates) is not int or self.candidates < 1):
            raise ValueError("Horizon and candidate count must be positive integers")
        if not 0 < self.gamma <= 1:
            raise ValueError("Discount must be in (0, 1]")


class MaskablePPOPrior:
    """Read the PPO action probabilities at a real observation."""

    def __init__(self, model):
        self.policy = model.policy
        self.policy.set_training_mode(False)

    @torch.inference_mode()
    def __call__(self, observation, mask):
        tensor, _ = self.policy.obs_to_tensor(observation)
        distribution = self.policy.get_distribution(tensor, action_masks=mask)
        return distribution.distribution.probs.squeeze(0).cpu().numpy()


class ShootPlanner:
    """Try PPO's highest-ranked legal first actions and Idle.

    A global blueprint edit uses its highest-prior legal region ID.
    Every imagined branch continues with Idle, which is always legal.
    The planner executes only the selected first action and replans
    from the next real observation and mask.
    """

    def __init__(self, world_model, prior, settings=PlanningSettings(), *, device="cpu"):
        self.world_model = world_model
        self.prior = prior
        self.settings = settings
        self.device = torch.device(device)
        actions = getattr(world_model, "env_spec", {}).get("actions", ())
        self.blueprint_edits = {
            action_id: (action["kind"], action["preset"])
            for action_id, action in enumerate(actions)
            if action["type"] == "modify_blueprint"
        }

    @torch.inference_mode()
    def __call__(self, observation, action_mask, *, remaining_decisions=None):
        mask = np.asarray(action_mask, dtype=bool)
        if mask.ndim != 1 or not mask.size or not mask[0]:
            raise ValueError("The current action mask must include legal Idle at ID 0")
        horizon = self.settings.horizon
        if remaining_decisions is not None:
            if type(remaining_decisions) is not int or remaining_decisions < 1:
                raise ValueError("Remaining decisions must be a positive integer")
            horizon = min(horizon, remaining_decisions)

        probabilities = np.asarray(self.prior(observation, mask))
        legal = np.flatnonzero(mask)
        if probabilities.shape != mask.shape or not np.isfinite(probabilities[legal]).all():
            raise ValueError("PPO prior must return a finite probability per legal action")
        order = np.argsort(-probabilities[legal], kind="stable")
        representatives = {}
        for action_id in legal[order]:
            key = self.blueprint_edits.get(action_id, action_id)
            representatives.setdefault(key, action_id)
            if len(representatives) == self.settings.candidates:
                break
        representatives.setdefault(0, 0)
        first_actions = np.fromiter(representatives.values(), dtype=np.int64)
        if len(first_actions) == 1:
            return int(first_actions[0])

        obs = torch.as_tensor(observation, dtype=torch.float32, device=self.device).unsqueeze(0)
        encoded = self.world_model.encode(obs)
        latent = encoded.expand(len(first_actions), *encoded.shape[1:])
        actions = torch.as_tensor(first_actions, dtype=torch.long, device=latent.device)
        idle_actions = torch.zeros_like(actions)
        scores = latent.new_zeros(len(first_actions))
        discount = 1.0
        for depth in range(horizon):
            choices = actions if depth == 0 else idle_actions
            next_latent = self.world_model.predict(latent, choices)
            reward = self.world_model.reward(latent, choices, next_latent)
            scores = scores + discount * reward
            discount *= self.settings.gamma
            latent = next_latent

        scores = scores.masked_fill(~torch.isfinite(scores), -torch.inf)
        # np.argsort and torch.argmax both preserve the first candidate for ties.
        return int(first_actions[scores.argmax().item()])
