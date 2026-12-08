"""Run a fresh valley with optional Heaven stewardship, locally or in the Summer viewer."""
import argparse
import json
from collections import deque
from itertools import islice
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
    parser.add_argument("--replay-out", type=Path, help="Write the seeded simulation as a viewer replay")
    parser.add_argument("--steward", action="store_true", help="Enable the reference Heaven policy")
    parser.add_argument("--settlement-resources", action="store_true", help="Use material-funded villages and sects")
    parser.add_argument("--legacy-forest", action="store_true", help="Use the original forest floor for paired comparisons")
    parser.add_argument("--legacy-village-sites", action="store_true", help="Use the gathering cell as the building site")
    parser.add_argument("--no-housing", action="store_true", help="Compare the same funded villages without individual houses")
    parser.add_argument("--no-roads", action="store_true", help="Disable footpaths, paving and road travel")
    args = parser.parse_args()
    if args.replay_out and (args.port or args.ticks < 1):
        parser.error("--replay-out requires a positive tick count and offline mode")
    seed = args.seed if args.seed is not None else secrets.randbits(31)
    scenario, soils = make_scenario(seed, clustered=True, forest_wfc=not args.legacy_forest)
    scenario["rules"]["weather_enabled"] = True
    orders = deque()
    if args.settlement_resources:
        scenario["cultivators"]["settlement_resources"] = True
        scenario["cultivators"]["village_siting"] = not args.legacy_village_sites
        scenario["cultivators"]["village_housing"] = not args.no_housing
        scenario["cultivators"]["village_roads"] = not args.no_roads
    auto = args.steward
    if auto or args.port:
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
                if orders and not auto:
                    order = orders.popleft()
                    try:
                        obs, _, terminated, truncated, info = env.step(0,player_order=order,on_tick=batch.append)
                        batch[0]["player_result"] = {"ok":True}
                    except ValueError as error:
                        if batch:
                            raise
                        obs, _, terminated, truncated, info = env.step(0,on_tick=batch.append)
                        batch[0]["player_result"] = {"ok":False,"reason":str(error)}
                elif auto:
                    primary, companion = policy.regional_pair(env, obs, info)
                    obs, _, terminated, truncated, info = env.step(primary, companion=companion, on_tick=batch.append)
                else:
                    obs, _, terminated, truncated, info = env.step(0, on_tick=batch.append)
                for frame in batch:
                    frame["controller"] = "auto" if auto else "manual"
                yield from batch
                if terminated or truncated:
                    return
    else:
        core = build_world(scenario, seed=seed)

        def frames():
            while not core.terminal_reason:
                yield core.step()

    core._cultivators.trace_gathering = bool(args.port or args.replay_out)
    core._herbivores.trace_browsing = bool(args.port or args.replay_out)
    ticks = frames()
    if args.settlement_resources and (args.replay_out or args.port):
        from god_model.env.village_chronicle import VillageChronicle

        chronicle = VillageChronicle()
        def narrated(stream):
            for frame in stream:
                notes = chronicle.observe(frame)
                if notes:
                    frame["village_story"] = notes
                yield frame
        ticks = narrated(ticks)
    if args.replay_out:
        with args.replay_out.open("xb") as output:
            output.write(core.json_line(dict(core.header(), landscape=soils)))
            for tick in islice(ticks, args.ticks):
                output.write(core.json_line(tick))
        return
    if args.port:
        with socket.create_connection(("127.0.0.1", args.port)) as peer:
            peer.sendall(core.json_line(dict(core.header(), landscape=soils)))
            incoming = peer.makefile("rb")
            while command := incoming.read(1):
                if command in (b"A", b"M"):
                    auto = command == b"A"
                    orders.clear()
                    continue
                if command == b"!":
                    order = json.loads(incoming.readline())
                    if not auto:
                        orders.append(order)
                    continue
                if command != b"+":
                    break
                frame = next(ticks, None)
                if frame is None:
                    break
                peer.sendall(core.json_line(frame))
        return
    print(f"seed={seed} size={WIDTH}x{HEIGHT}", flush=True)
    for i, tick in enumerate(islice(ticks, args.ticks)):
        if args.steward and tick["action"]["type"] != "none":
            print(i, tick["action"], flush=True)
        if i in (0,24,49,99,args.ticks-1):
            print(i, tick["total_energy"], dict(Counter(e["kind"] for e in tick["entities"])), flush=True)


if __name__ == "__main__":
    main()
