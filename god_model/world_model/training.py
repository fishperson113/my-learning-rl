"""Train and evaluate action-conditioned JEPA on held-out episodes."""

from dataclasses import asdict, dataclass
from hashlib import file_digest
import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F
from torch.utils.data import DataLoader

from .dataset import TransitionWindows, canonical_spec, load_transitions
from .model import CHECKPOINT_VERSION, JEPA


@dataclass(frozen=True)
class JEPASettings:
    epochs: int = 15
    batch_size: int = 64
    train_horizon: int = 3
    validation_horizons: tuple[int, ...] = (1, 3, 5, 10, 20)
    width: int = 32
    latent_channels: int = 16
    action_channels: int = 8
    learning_rate: float = 1e-3
    ema_decay: float = 0.99
    variance_weight: float = 0.35
    reward_weight: float = 0.5
    seed: int = 0
    cpu_threads: int = 2

    def __post_init__(self):
        for name in ("epochs", "batch_size", "train_horizon", "width", "latent_channels", "action_channels",
                     "cpu_threads"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"Expected a positive integer for {name}")
        horizons = tuple(self.validation_horizons)
        if not horizons or any(type(h) is not int or h < 1 for h in horizons) or len(set(horizons)) != len(horizons):
            raise ValueError("Validation horizons must be distinct positive integers")
        object.__setattr__(self, "validation_horizons", tuple(sorted(horizons)))
        if type(self.seed) is not int or not 0 <= self.seed < 2**63:
            raise ValueError("Training seed must be a nonnegative 63-bit integer")
        if (not isfinite(self.learning_rate) or self.learning_rate <= 0 or not 0 <= self.ema_decay < 1
                or not isfinite(self.variance_weight) or self.variance_weight <= 0
                or not isfinite(self.reward_weight) or self.reward_weight <= 0):
            raise ValueError("Invalid JEPA optimization settings")


def resolve_device(device):
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    resolved = torch.device(device)
    if resolved.type not in {"cpu", "cuda"}:
        raise ValueError("JEPA training supports CPU or CUDA")
    if resolved.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable in this PyTorch environment")
    return resolved


@torch.no_grad()
def _normalizers(model, episodes):
    channel_sum = np.zeros(len(model.env_spec["layers"]))
    channel_squares = np.zeros_like(channel_sum)
    pixel_count = 0
    for episode in episodes:
        observation = episode.observation
        channel_sum += np.sum(observation, axis=(0, 2, 3), dtype=np.float64)
        channel_squares += np.square(observation, dtype=np.float64).sum(axis=(0, 2, 3))
        pixel_count += observation.shape[0] * observation.shape[2] * observation.shape[3]
    mean = channel_sum / pixel_count
    variance = (channel_squares / pixel_count - np.square(mean)).clip(0)
    model.observation_mean.copy_(torch.from_numpy(mean)[None, :, None, None])
    model.observation_scale.copy_(torch.from_numpy(np.sqrt(variance).clip(1e-4))[None, :, None, None])
    rewards = np.concatenate([episode.reward for episode in episodes]).astype(np.float64)
    model.reward_mean.fill_(rewards.mean())
    model.reward_scale.fill_(max(0.01, rewards.std()))


def _target_sequence(model, observations):
    batch, length = observations.shape[:2]
    latents = model.encode_target(observations.flatten(0, 1))
    return latents.reshape(batch, length, *latents.shape[1:])


def _forecast(model, start, actions):
    latent = start
    for action in actions.unbind(dim=1):
        prediction = model.predict(latent, action)
        yield prediction, model.reward(latent, action, prediction)
        latent = prediction


def _train_epoch(model, loader, optimizer, settings, device):
    model.train()
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    start_time = perf_counter()
    totals = torch.zeros(4, device=device)
    examples = 0
    for batch in loader:
        observations, actions, rewards = (batch[key].to(device, non_blocking=True)
                                          for key in ("observation", "action", "reward"))
        batch_size = len(observations)
        targets = _target_sequence(model, observations[:, 1:])
        start = model.encode(observations[:, 0])
        predictions, predicted_rewards = zip(*_forecast(model, start, actions), strict=True)
        prediction_loss = F.mse_loss(torch.stack(predictions, dim=1), targets)
        reward_error = (torch.stack(predicted_rewards, dim=1) - rewards) / model.reward_scale
        reward_loss = reward_error.square().mean()
        # Variation is measured across examples at each location, so static spatial structure cannot pass.
        spread = (start.var(dim=0, correction=0) + 1e-4).sqrt()
        variance_loss = F.relu(0.25 - spread).mean()
        loss = prediction_loss + settings.reward_weight * reward_loss + settings.variance_weight * variance_loss
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0, error_if_nonfinite=True)
        optimizer.step()
        model.update_target(settings.ema_decay)
        examples += batch_size
        totals += torch.stack((loss, prediction_loss, reward_loss, variance_loss)).detach() * batch_size
    losses = dict(zip(("loss", "latent_mse", "scaled_reward_mse", "variance_penalty"),
                      (totals / examples).tolist(), strict=True))
    seconds = perf_counter() - start_time
    return {**losses, "examples": examples, "batches": len(loader), "seconds": seconds,
            "windows_per_second": examples / seconds}


def _free_qi(observation, total_energy, qi_channel):
    # HeavenEnv stores the grid Qi layer divided by the conserved episode energy.
    normalized_total = observation[..., qi_channel, :, :].sum(dim=(-2, -1), dtype=torch.float64)
    return (normalized_total * total_energy.clamp_min(1)).round()


@torch.inference_mode()
def _fit_probes(model, episodes, batch_size, device, qi_channel):
    features, labels = [], []
    for episode in episodes:
        for offset in range(0, len(episode.observation), batch_size):
            observation = torch.from_numpy(episode.observation[offset:offset + batch_size])
            encoded = model.encode_target(observation.to(device))
            features.append(model.probe_features(encoded).cpu().double())
            total = torch.from_numpy(episode.total_energy[offset:offset + batch_size]).double()
            labels.append(torch.stack((total, _free_qi(observation, total, qi_channel)), dim=1))
    x, y = torch.cat(features), torch.cat(labels)
    x_mean, y_mean = x.mean(dim=0), y.mean(dim=0)
    centered_x, centered_y = x - x_mean, y - y_mean
    gram = centered_x.T @ centered_x + torch.eye(x.shape[1], dtype=x.dtype) * (len(x) * 1e-3)
    coefficients = torch.linalg.solve(gram, centered_x.T @ centered_y)
    bias = y_mean - x_mean @ coefficients
    model.energy_coef.copy_(coefficients[:, 0])
    model.energy_bias.copy_(bias[0])
    stats = [{"train_label_mean": mean, "train_label_std": std}
             for mean, std in zip(y_mean.tolist(), y.std(dim=0, correction=0).tolist(), strict=True)]
    return (*stats, (coefficients[:, 1].to(device), bias[1].to(device)))


def _representation(samples):
    pooled = torch.cat(samples).double()
    centered = pooled - pooled.mean(dim=0)
    covariance = centered.T @ centered / len(pooled)
    spectrum = torch.linalg.eigvalsh(covariance).clamp_min(0)
    variance = spectrum.sum().item()
    effective_rank = 0.0
    if variance > 1e-12:
        probabilities = spectrum / variance
        effective_rank = (-(probabilities * probabilities.clamp_min(1e-12).log()).sum()).exp().item()
    return {"mean_channel_std": centered.square().mean(dim=0).sqrt().mean().item(),
            "pooled_effective_rank": effective_rank, "pooled_channels": pooled.shape[1]}


@torch.inference_mode()
def _evaluate(model, loader, horizons, probe, free_probe, device, qi_channel):
    model.eval()
    keys = ("latent_mse", "persistence_mse", "reward_mae", "mean_train_reward_mae",
            "energy_mae", "encoded_energy_mae", "mean_train_energy_mae", "free_qi_mae", "free_qi_persistence_mae")
    sums = torch.zeros(len(horizons), len(keys), dtype=torch.float64, device=device)
    counts = torch.zeros(len(horizons), dtype=torch.long, device=device)
    index = {horizon: i for i, horizon in enumerate(horizons)}
    samples = []
    free_coef, free_bias = free_probe
    for batch in loader:
        observation, actions, rewards, energy, valid_steps = (batch[key].to(device, non_blocking=True)
                                                              for key in ("observation", "action", "reward",
                                                                          "total_energy", "valid_steps"))
        target = _target_sequence(model, observation)
        start = model.encode(observation[:, 0])
        samples.append(start.mean(dim=(2, 3)).cpu())
        free_qi = _free_qi(observation, energy, qi_channel)
        for step, (prediction, reward) in enumerate(_forecast(model, start, actions), 1):
            if step not in index:
                continue
            next_energy = energy[:, step].double()
            predicted_free_qi = model.probe_features(prediction).double() @ free_coef + free_bias
            measures = (
                (prediction - target[:, step]).square().flatten(1).mean(dim=1),
                (target[:, 0] - target[:, step]).square().flatten(1).mean(dim=1),
                (reward - rewards[:, step - 1]).abs(),
                (model.reward_mean - rewards[:, step - 1]).abs(),
                (model.energy(prediction) - next_energy).abs(),
                (model.energy(target[:, step]) - next_energy).abs(),
                (probe["train_label_mean"] - next_energy).abs(),
                (predicted_free_qi - free_qi[:, step]).abs(),
                (free_qi[:, 0] - free_qi[:, step]).abs(),
            )
            valid = valid_steps >= step
            counts[index[step]] += valid.sum()
            sums[index[step]] += torch.where(valid, torch.stack(measures), 0).sum(dim=1)

    rollout = {}
    for horizon, examples, totals in zip(horizons, counts.tolist(), sums.tolist(), strict=True):
        metrics = {key: value / examples if examples else None for key, value in zip(keys, totals, strict=True)}
        baseline = metrics["persistence_mse"]
        metrics["latent_skill"] = 1 - metrics["latent_mse"] / baseline if baseline and baseline > 1e-12 else None
        rollout[str(horizon)] = {"samples": examples, "eligible_fraction": examples / len(loader.dataset), **metrics}
    return rollout, _representation(samples)


def _manifest_hash(directory):
    path = Path(directory)
    if path.is_dir():
        path = path / "manifest.json"
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _write_output(path, output):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        staged = Path(directory) / path.name
        if isinstance(output, str):
            staged.write_text(output, encoding="utf-8")
        else:
            with staged.open("wb") as stream:
                torch.save(output, stream)
        staged.replace(path)


def fit_jepa(directory, checkpoint, *, settings=None, device="auto", metrics_path=None,
             expected_env_spec=None, progress=None):
    """Fit JEPA, evaluate at fixed horizons, and save a reusable checkpoint and JSON metrics."""
    checkpoint = Path(checkpoint)
    metrics_path = Path(metrics_path) if metrics_path is not None else checkpoint.with_suffix(".json")
    if checkpoint.resolve() == metrics_path.resolve():
        raise ValueError("The checkpoint and metrics must use separate paths")
    for path in (checkpoint, metrics_path):
        if path.exists():
            raise FileExistsError(path)
    manifest, episodes = load_transitions(directory, expected_env_spec=expected_env_spec)
    settings = settings or JEPASettings()
    device = resolve_device(device)
    threads_before = torch.get_num_threads()
    if device.type == "cpu":
        torch.set_num_threads(settings.cpu_threads)
    try:
        model, metrics = _fit(manifest, episodes, _manifest_hash(directory), settings, device, progress)
    finally:
        if device.type == "cpu":
            torch.set_num_threads(threads_before)
    metrics = canonical_spec(metrics)
    serialized = json.dumps(metrics, indent=2, allow_nan=False) + "\n"
    _write_output(checkpoint, {"checkpoint_version": CHECKPOINT_VERSION, "env_spec": model.env_spec,
                               "model_config": model.model_config, "state_dict": model.state_dict(),
                               "metrics": metrics})
    _write_output(metrics_path, serialized)
    return metrics


def _fit(manifest, episodes, manifest_hash, settings, device, progress):
    torch.manual_seed(settings.seed)
    train = TransitionWindows(episodes["train"], settings.train_horizon)
    if not train:
        raise ValueError("Training episodes are shorter than the configured training horizon")
    validation_horizon = min(max(settings.validation_horizons), max(len(ep.action) for ep in episodes["validation"]))
    validation = TransitionWindows(episodes["validation"], validation_horizon, include_partial=True)
    loader_options = {"batch_size": settings.batch_size, "pin_memory": device.type == "cuda"}
    train_loader = DataLoader(train, shuffle=True, generator=torch.Generator().manual_seed(settings.seed),
                              **loader_options)
    validation_loader = DataLoader(validation, **loader_options)
    model = JEPA(manifest["env_spec"], width=settings.width, latent_channels=settings.latent_channels,
                 action_channels=settings.action_channels).to(device)
    _normalizers(model, episodes["train"])
    optimizer = torch.optim.AdamW((parameter for parameter in model.parameters() if parameter.requires_grad),
                                  lr=settings.learning_rate)
    history = []
    for epoch in range(1, settings.epochs + 1):
        history.append({"epoch": epoch, **_train_epoch(model, train_loader, optimizer, settings, device)})
        if progress is not None:
            progress(history[-1])

    qi_channel = model.env_spec["layers"].index("qi")
    probe, free_stats, free_probe = _fit_probes(model, episodes["train"], settings.batch_size, device, qi_channel)
    val_energy = np.concatenate([episode.total_energy for episode in episodes["validation"]])
    probe["validation_label_std"] = float(val_energy.std(dtype=np.float64))
    probe["informative_labels"] = probe["train_label_std"] > 0 and probe["validation_label_std"] > 0
    val_free_qi = torch.cat([_free_qi(torch.from_numpy(ep.observation), torch.from_numpy(ep.total_energy), qi_channel)
                            for ep in episodes["validation"]])
    free_stats.update(validation_label_mean=val_free_qi.mean().item(),
                      validation_label_std=val_free_qi.std(correction=0).item(),
                      validation_label_min=val_free_qi.min().item(), validation_label_max=val_free_qi.max().item())
    rollout, representation = _evaluate(model, validation_loader, settings.validation_horizons, probe, free_probe,
                                        device, qi_channel)
    return model, {
        "checkpoint_version": CHECKPOINT_VERSION,
        "environment": model.env_spec,
        "dataset": {"manifest_sha256": manifest_hash, "splits": manifest["splits"],
                    "policies": manifest["policies"], "ppo_checkpoint": manifest.get("ppo_checkpoint"),
                    "training_windows": len(train), "validation_windows": len(validation)},
        "settings": asdict(settings),
        "device": str(device),
        "training": history,
        "rollout": rollout,
        "representation": representation,
        "energy_probe": probe,
        "free_qi_probe": free_stats,
    }
