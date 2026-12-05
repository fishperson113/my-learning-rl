"""Follow one natural valley region. Start observing intervention choices after food cargo is lost."""
import argparse
import gzip
import json
from contextlib import ExitStack
from pathlib import Path

from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.env.valley import make_scenario


def run(seed, center, ticks, output, idle=False, record=False):
    config, landscape = make_scenario(seed, clustered=True)
    config["cultivators"]["settlement_resources"] = True
    env = HeavenEnv(config, region_size=6, max_steps=ticks, collapse_steps=ticks)
    obs, info = env.reset(seed=seed)
    core = env.core
    policy = Steward()
    cx, cy = center
    policy.allowed_powers = {"tribulation", "smooth_qi"}
    def nearby(x, y):
        return abs(x-cx) <= 12 and abs(y-cy) <= 8
    started = False
    history = []
    casts = []
    output.mkdir(parents=True, exist_ok=True)
    tag = f"{seed}-{'wait' if idle else 'watch'}"
    with ExitStack() as stack:
        stream = stack.enter_context(gzip.open(output/(tag+".jsonl.gz"), "wb", compresslevel=1)) if record else None
        if stream:
            stream.write(core.json_line(dict(core.header(), landscape=landscape)))
        while core.tick < ticks:
            index, reason = 0, "observe"
            if started and not idle:
                mask = info["action_mask"].copy()
                for i in mask.nonzero()[0]:
                    opt = env.actions[i]
                    if i and opt["type"] not in policy.allowed_powers:
                        mask[i] = False
                    elif i:
                        x,y,w,h = opt["region"]
                        mask[i] = nearby(x,y) and nearby(x+w-1,y+h-1)
                index, reason = policy.decide(env, obs, dict(info, action_mask=mask))
            if index:
                casts.append(dict(t=core.tick, reason=reason, action=env.actions[index]))
            batch = []
            obs, _, done, truncated, info = env.step(index,on_tick=batch.append)
            for f in batch:
                if stream:
                    stream.write(core.json_line(f))
                local = [a for a in f["entities"] if nearby(a["x"],a["y"]) and a["kind"] in ("sect","mortal","village","cultivator")]
                events = [e for e in f["events"] if nearby(e.get("x",-100),e.get("y",-100)) or
                          e["type"] in ("tribulation_result","smooth_qi","qi_transport") and index]
                started |= any(e["type"]=="cargo_dropped" and e["item"]=="food" for e in events)
                history.append(dict(t=f["t"],actors=local,events=events))
            if done or truncated:
                break
    (output/(tag+".json")).write_text(json.dumps(dict(seed=seed,center=center,casts=casts,history=history)))
    return casts

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed",type=int)
    parser.add_argument("x",type=int)
    parser.add_argument("y",type=int)
    parser.add_argument("ticks",type=int)
    parser.add_argument("output",type=Path)
    parser.add_argument("--idle",action="store_true")
    parser.add_argument("--record",action="store_true")
    a=parser.parse_args()
    print(run(a.seed,(a.x,a.y),a.ticks,a.output,a.idle,a.record),flush=True)
