"""Paired checkpoint transfer test on the current resource valley."""

import argparse
import gzip
import hashlib
import json
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.env.valley import make_scenario


def compare(job, checkpoint, output, steps, film_seed):
    seed, policy = job
    env = HeavenEnv({"generator": "resource-valley-v1"}, max_steps=steps)
    obs, info = env.reset(seed=seed)
    steward = Steward()
    if policy == "steward_shared":
        with zipfile.ZipFile(checkpoint) as archive:
            old = json.loads(archive.read("data"))["training_spec"]["environment"][
                "actions"
            ]
        supported = {json.dumps(a, sort_keys=True) for a in old}
        shared = np.array(
            [json.dumps(a, sort_keys=True) in supported for a in env.actions]
        )
    if policy == "ppo":
        import torch
        from god_model.rl.ppo import MaskablePPO

        torch.set_num_threads(1)
        model = MaskablePPO.load(checkpoint, device="cpu")
        spec = model.training_spec["environment"]
        current = env.environment_spec()
        for key in ("layers", "shape", "ticks_per_step", "weights"):
            if spec[key] != current[key]:
                raise ValueError(f"Incompatible {key}")
        options = {json.dumps(a, sort_keys=True): i for i, a in enumerate(env.actions)}
        ids = np.array(
            [options[json.dumps(a, sort_keys=True)] for a in spec["actions"]]
        )
        assert len(set(ids)) == len(ids) == model.action_space.n
    core = env.core
    energy = core.total_energy
    initial = dict(info["population"])
    digest = hashlib.sha256(obs.tobytes()).hexdigest()
    rows = []
    counts = Counter()
    film = None
    if seed == film_seed and policy != "steward_shared":
        film = gzip.open(output / f"{seed}-{policy}.jsonl.gz", "wb", compresslevel=1)
        _, landscape = make_scenario(seed, clustered=True)
        film.write(core.json_line(dict(core.header(), landscape=landscape)))

    def record(frame):
        if film:
            film.write(core.json_line(frame))

    try:
        while True:
            if policy == "ppo":
                pred, _ = model.predict(
                    obs, action_masks=info["action_mask"][ids], deterministic=True
                )
                choice, reason = int(ids[pred.item()]), None
            else:
                view = (
                    dict(info, action_mask=info["action_mask"] & shared)
                    if policy == "steward_shared"
                    else info
                )
                choice, reason = steward.decide(env, obs, view)
            start = core.tick
            obs, r, done, trunc, info = env.step(
                choice, on_tick=record if film else None
            )
            assert not info["invalid_action"] and energy == info["total_energy"]
            a = info["applied_action"]
            parts = [a[k] for k in ("type", "kind", "preset") if k in a]
            if a["type"] == "change_terrain":
                parts.append(a["target"])
            label = "/".join(parts)
            counts[label] += 1
            rows.append(
                dict(
                    t=start,
                    end=core.tick,
                    action=a,
                    reason=reason,
                    cost=info["intervention_energy"],
                    reward=float(r),
                    population=info["population"],
                    free_qi=int(core.qi.sum()),
                    guild=info["reward_components"]["guild_viability"],
                    forage=info["reward_components"]["forage_coverage"],
                    food=info["reward_components"]["food_security"],
                    harm=info["reward_components"]["civilian_harm"],
                )
            )
            if done or trunc:
                break
    finally:
        if film:
            film.close()
        env.close()
    report = dict(
        seed=seed,
        policy=policy,
        checkpoint=checkpoint.name if policy == "ppo" else None,
        initial_digest=digest,
        initial_population=initial,
        terminal=core.terminal_reason,
        ticks=core.tick,
        actions=counts,
        decisions=rows,
    )
    (output / f"{seed}-{policy}.json").write_text(json.dumps(report))
    return seed, policy, core.tick, dict(counts)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--seeds", nargs="+", type=int, required=True)
    p.add_argument("--steps", type=int, default=400)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument(
        "--policies",
        nargs="+",
        choices=("ppo", "steward", "steward_shared"),
        default=("ppo", "steward"),
    )
    a = p.parse_args()
    a.output.mkdir(exist_ok=True, parents=True)
    jobs = [(s, w) for s in a.seeds for w in a.policies]
    with ProcessPoolExecutor(a.workers) as pool:
        for result in pool.map(
            partial(
                compare,
                checkpoint=a.checkpoint,
                output=a.output,
                steps=a.steps,
                film_seed=a.seeds[0],
            ),
            jobs,
        ):
            print(result, flush=True)
