"""Compare a witnessed Heavenly Tribulation to restraint on the same valley."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward


def measure(env, action, totals, witnesses):
    def record(frame):
        for event in frame["events"]:
            kind = event["type"]
            if kind in ("demonic_drain", "village_burn"):
                totals[kind] += 1
                totals["lost_food"] += event.get("lost_food", 0)
                witnesses.append((event["attacker_id"], kind, event["target_id"]))
            if kind == "death" and event.get("cause") == "demonic_drain":
                totals["drain_deaths"] += 1
    out = env.step(action, on_tick=record)
    assert not out[-1]["invalid_action"] and out[-1]["total_energy"] == env.energy_scale
    return out


def compare_snapshot(env, action, victim_ids):
    rows = []
    for first in (0, action):
        branch = deepcopy(env)
        counts = Counter()
        for i in range(6):
            _, _, done, truncated, info = measure(branch, first if i == 0 else 0, counts, [])
            if done or truncated:
                break
        surviving = {e["id"] for e in branch.entities if e["kind"] in ("mortal", "cultivator")}
        rows.append(dict(strike=bool(first), events=dict(counts), ticks=(i+1)*env.interval,
                         survivors=sorted(surviving.intersection(victim_ids)),
                         mortals=info["population"].get("mortal", 0)))
        branch.close()
    return rows


def episode(seed, allow, *, indiscriminate=False):
    env = HeavenEnv({"generator": "idle-valley-v1"})
    obs, info = env.reset(seed=seed)
    totals, attacks, strikes = Counter(), [], []
    policy = Steward()
    snapshot = None
    reward_sum = 0.
    unwitnessed = 0
    while True:
        if not allow:
            info["action_mask"] = info["action_mask"].copy()
            for index, a in enumerate(env.actions):
                if a["type"] == "tribulation":
                    info["action_mask"][index] = False
        legal_strikes = [i for i, a in enumerate(env.actions)
                         if indiscriminate and a["type"] == "tribulation" and info["action_mask"][i]]
        action = legal_strikes[0] if legal_strikes else policy(env, obs, info)
        chosen = env.actions[action]
        if chosen["type"] == "tribulation":
            key, _ = env.core._cultivators.tribulation_target(chosen["region"])
            evidence = [e for group in attacks[-3:] for e in group if e[0] == key]
            assert indiscriminate or len(evidence) >= 2
            if snapshot is None:
                victims = {e[2] for e in evidence if e[1] == "demonic_drain"}
                snapshot = compare_snapshot(env, action, victims)
            strikes.append(dict(tick=env.core.tick, target=key, evidence=evidence))
        witnesses = []
        obs, reward, done, truncated, info = measure(env, action, totals, witnesses)
        if chosen["type"] == "tribulation":
            assert info["intervention_effect"]["target_id"] == key
        unwitnessed += int(info["reward_components"]["unwitnessed_strike"])
        reward_sum += reward
        attacks.append(witnesses)
        if done or truncated:
            break
    env.close()
    return dict(seed=seed, allow=allow, indiscriminate=indiscriminate, ticks=env.core.tick, events=dict(totals), strikes=strikes,
                unwitnessed=unwitnessed, snapshot=snapshot, final=info["population"], total_reward=round(reward_sum, 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include-spam", action="store_true", help="Also strike as soon as any region is legal")
    args = parser.parse_args()
    rows = [episode(args.seed, allow) for allow in (True, False)]
    if args.include_spam:
        rows.append(episode(args.seed, True, indiscriminate=True))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2), encoding="utf8")
