"""A spatial JEPA conditioned on HeavenEnv's discrete regional actions."""

from copy import deepcopy
import json

import torch
from torch import nn
from torch.nn import functional as F

from .dataset import canonical_spec


CHECKPOINT_VERSION = 1


def _action_geometry(actions, height, width):
    families = {}
    indices = []
    masks = torch.zeros(len(actions), 1, height, width)
    for index, action in enumerate(actions):
        family = json.dumps({key: value for key, value in action.items() if key != "region"}, sort_keys=True)
        indices.append(families.setdefault(family, len(families)))
        if action["region"] is not None:
            x, y, w, h = action["region"]
            masks[index, 0, y:y + h, x:x + w] = 1
    return torch.tensor(indices), F.avg_pool2d(masks, 2, ceil_mode=True), len(families)


class JEPA(nn.Module):
    """Encode [B,C,H,W], predict a spatial latent, and estimate immediate reward."""

    def __init__(self, env_spec, *, width=32, latent_channels=16, action_channels=8):
        super().__init__()
        self.env_spec = canonical_spec(env_spec)
        self.model_config = {"width": width, "latent_channels": latent_channels, "action_channels": action_channels}
        channels = len(self.env_spec["layers"])
        height, grid_width = self.env_spec["shape"]
        families, masks, count = _action_geometry(self.env_spec["actions"], height, grid_width)
        self.register_buffer("action_family", families)
        self.register_buffer("action_mask", masks)
        self.register_buffer("observation_mean", torch.zeros(1, channels, 1, 1))
        self.register_buffer("observation_scale", torch.ones(1, channels, 1, 1))
        self.register_buffer("reward_mean", torch.zeros(()))
        self.register_buffer("reward_scale", torch.ones(()))
        self.register_buffer("energy_coef", torch.zeros(latent_channels * 4, dtype=torch.float64))
        self.register_buffer("energy_bias", torch.zeros((), dtype=torch.float64))

        self.encoder = nn.Sequential(
            nn.Conv2d(channels, width, 3, stride=2, padding=1),
            nn.GroupNorm(1, width),
            nn.SiLU(),
            nn.Conv2d(width, latent_channels, 3, padding=1),
        )
        self.target_encoder = deepcopy(self.encoder).requires_grad_(False)
        self.action_embedding = nn.Embedding(count, action_channels)
        self.predictor = nn.Sequential(
            nn.Conv2d(latent_channels + action_channels + 1, width, 3, padding=1),
            nn.SiLU(),
            nn.Conv2d(width, latent_channels, 3, padding=1),
        )
        nn.init.normal_(self.predictor[-1].weight, std=0.005)
        nn.init.zeros_(self.predictor[-1].bias)
        self.reward_head = nn.Sequential(
            nn.Linear(10 * latent_channels + action_channels + 4, width * 2),
            nn.SiLU(),
            nn.Linear(width * 2, 1),
        )

    def _normalized(self, observation):
        return ((observation - self.observation_mean) / self.observation_scale).clamp(-8, 8)

    def encode(self, observation):
        return self.encoder(self._normalized(observation))

    @torch.no_grad()
    def encode_target(self, observation):
        return self.target_encoder(self._normalized(observation))

    def _action(self, action):
        return self.action_embedding(self.action_family[action]), self.action_mask[action]

    def predict(self, latent, action):
        action_context, region = self._action(action)
        broadcast = action_context[:, :, None, None].expand(-1, -1, *latent.shape[-2:])
        return latent + self.predictor(torch.cat((latent, broadcast, region), dim=1))

    def reward(self, latent, action, z_after=None):
        """Predict the weighted HeavenEnv reward in its original units."""
        if z_after is None:
            z_after = self.predict(latent, action)
        action_context, region = self._action(action)
        region_area = region.sum(dim=(2, 3)).clamp_min(1)
        local_before = (latent * region).sum(dim=(2, 3)) / region_area
        local_after = (z_after * region).sum(dim=(2, 3)) / region_area
        features = torch.cat((self.probe_features(latent), self.probe_features(z_after),
                              local_before, local_after, action_context, self.probe_features(region)), dim=1)
        return self.reward_head(features).squeeze(-1) * self.reward_scale + self.reward_mean

    @torch.no_grad()
    def update_target(self, decay):
        for target, online in zip(self.target_encoder.parameters(), self.encoder.parameters(), strict=True):
            target.lerp_(online, 1 - decay)

    @staticmethod
    def probe_features(latent):
        return F.adaptive_avg_pool2d(latent, 2).flatten(1)

    def energy(self, latent):
        """Predict total world Qi using the frozen-representation linear probe."""
        return self.probe_features(latent).to(self.energy_coef.dtype) @ self.energy_coef + self.energy_bias


def load_jepa(path, *, device="cpu", expected_env_spec=None):
    """Load a JEPA checkpoint in inference mode and optionally validate its exact environment."""
    saved = torch.load(path, map_location=device, weights_only=True)
    if saved.get("checkpoint_version") != CHECKPOINT_VERSION:
        raise ValueError("Unsupported JEPA checkpoint version")
    env_spec = saved["env_spec"]
    if expected_env_spec is not None and canonical_spec(expected_env_spec) != env_spec:
        raise ValueError("JEPA checkpoint environment does not match the requested environment")
    model = JEPA(env_spec, **saved["model_config"]).to(device)
    model.load_state_dict(saved["state_dict"])
    model.metrics = saved["metrics"]
    model.data_seeds = model.metrics["dataset"]["splits"]
    return model.eval()
