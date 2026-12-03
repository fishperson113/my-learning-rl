"""Run a fresh valley with optional Heaven stewardship, locally or in the Summer viewer."""
import argparse
from collections import Counter
from pathlib import Path
import secrets
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from god_model.env.scenario import build_world

from god_model.env.valley import HEIGHT, WIDTH, make_scenario


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--ticks", type=int, default=100)
    parser.add_argument("--port", type=int)
    parser.add_argument("--steward", action="store_true", help="Enable the reference Heaven policy")
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else secrets.randbits(31)
    scenario, soils = make_scenario(seed)
    if args.steward:
        from god_model.env.heaven import HeavenEnv
        from god_model.env.steward import Steward

        env = HeavenEnv(scenario, region_size=12, max_steps=sys.maxsize, collapse_steps=sys.maxsize)
        obs, info = env.reset(seed=seed)
        core = env.core
        policy = Steward()

        def frames():
            nonlocal obs, info
            while True:
                batch = []
                obs, _, _, _, info = env.step(policy(env, obs, info), on_tick=batch.append)
                yield from batch
    else:
        core = build_world(scenario, seed=seed)

        def frames():
            while True:
                yield core.step()

    ticks = frames()
    if args.port:
        with socket.create_connection(("127.0.0.1", args.port)) as peer:
            peer.sendall(core.json_line(dict(core.header(), landscape=soils)))
            while peer.recv(1) == b"+":
                peer.sendall(core.json_line(next(ticks)))
        return
    print(f"seed={seed} size={WIDTH}x{HEIGHT}", flush=True)
    for i in range(args.ticks):
        tick = next(ticks)
        if args.steward and tick["action"]["type"] != "none":
            print(i, tick["action"], flush=True)
        if i in (0,24,49,99,args.ticks-1):
            print(i, tick["total_energy"], dict(Counter(e["kind"] for e in tick["entities"])), flush=True)


if __name__ == "__main__":
    main()
