"""Seed and run a fresh valley without interventions, or serve it to the Summer viewer."""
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
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else secrets.randbits(31)
    scenario, soils = make_scenario(seed)
    core = build_world(scenario, seed=seed)
    if args.port:
        with socket.create_connection(("127.0.0.1", args.port)) as peer:
            peer.sendall(core.json_line(dict(core.header(), landscape=soils)))
            while peer.recv(1) == b"+":
                peer.sendall(core.json_line(core.step()))
        return
    print(f"seed={seed} size={WIDTH}x{HEIGHT}", flush=True)
    for i in range(args.ticks):
        tick = core.step()
        assert tick["action"]["type"] == "none"
        if i in (0,24,49,99,args.ticks-1):
            print(i, tick["total_energy"], dict(Counter(e["kind"] for e in tick["entities"])), flush=True)


if __name__ == "__main__":
    main()
