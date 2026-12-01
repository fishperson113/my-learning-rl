"""Tick-level ecology, decisions, and replay for a real HeavenEnv episode."""

from collections import Counter, defaultdict, deque
from contextlib import contextmanager
from operator import index
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from god_model.env.heaven import REALMS, SPECIES, TERRAIN


GROUPS = (*SPECIES, "cultivator", *REALMS, "village", "sect")


def ppo_policy(model):
    """Adapt a MaskablePPO model to the same callable used by hand-written policies."""
    def choose(env, obs, info):
        action, _ = model.predict(obs, action_masks=info["action_mask"], deterministic=True)
        return int(action.item())

    return choose


def _neighbors(y, x):
    return ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x))


def _prey_distances(env):
    people = env.core._cultivators
    mortals_active = people is not None and people.config.mortal_ecology
    prey = {(entity["y"], entity["x"]) for entity in env.entities
            if entity["kind"] == "herbivore" or (mortals_active and entity["kind"] == "mortal")}
    attack_cells = prey.copy()
    if env.core.rules.melee_range:
        for y, x in prey:
            attack_cells.update(_neighbors(y, x))
    terrain = env.core.terrain
    height, width = terrain.shape
    distances = {cell: 0 for cell in attack_cells if 0 <= cell[0] < height and 0 <= cell[1] < width
                 and terrain[cell] != 1}
    queue = deque(distances)
    while queue:
        cell = queue.popleft()
        for y, x in _neighbors(*cell):
            if 0 <= y < height and 0 <= x < width and terrain[y, x] != 1 and (y, x) not in distances:
                distances[y, x] = distances[cell] + 1
                queue.append((y, x))
    return distances


def _release_distances(core, region, prey_distances):
    x, y, w, h = region
    rows, columns = (core.terrain[y:y + h, x:x + w] != 1).nonzero()
    dry = [(y + int(row), x + int(col)) for row, col in zip(rows, columns, strict=True)]
    return [prey_distances.get(dry[i % len(dry)]) for i in range(core.rules.creation_count)]


def _release_placement(distances, prey_distances):
    if not prey_distances:
        return "no_prey"
    if all(distance is None for distance in distances):
        return "unreachable"
    if any(distance is None for distance in distances):
        return "partly_reachable"
    if median(distances) <= 1:
        return "near"
    if min(distances) >= 4 and max(distances) <= 8:
        return "far"
    return "other"


def placement_policy(env, obs, info):
    """Restore absent predators where at least one founder can reach prey in two steps."""
    if info["population"].get("predator", 0):
        return 0
    prey_distances = _prey_distances(env)
    if not prey_distances:
        return 0
    best_id, best_distances = 0, None
    for action_id in info["action_mask"].nonzero()[0]:
        action = env.actions[action_id]
        if action["type"] != "create_species" or action["kind"] != "predator":
            continue
        distances = _release_distances(env.core, action["region"], prey_distances)
        score = sorted(float("inf") if distance is None else distance for distance in distances)
        if score[0] <= 2 and (best_distances is None or score < best_distances):
            best_id, best_distances = int(action_id), score
    return best_id


def _presence(counts):
    first_present = next((tick for tick, n in enumerate(counts) if n), None)
    first_absent = next((tick for tick, n in enumerate(counts) if not n), None)
    first_extinction = next((tick for tick in range(1, len(counts))
                             if counts[tick - 1] and not counts[tick]), None)
    first_return = (None if first_extinction is None else
                    next((tick for tick in range(first_extinction + 1, len(counts)) if counts[tick]), None))
    return {"present_ticks": sum(n > 0 for n in counts[1:]), "first_present_tick": first_present,
            "first_absent_tick": first_absent, "first_extinction_tick": first_extinction,
            "first_return_tick": first_return}


def _phases(populations):
    length, extra = divmod(len(populations["tree"]) - 1, 3)
    phases, start = [], 1
    for phase_index, name in enumerate(("early", "middle", "late")):
        end = start + length + (phase_index < extra) - 1
        if end < start:
            break
        phases.append({
            "phase": name, "start_tick": start, "end_tick": end,
            "population": {
                kind: {"mean": mean(counts[start:end + 1]), "min": min(counts[start:end + 1]),
                       "max": max(counts[start:end + 1]), "net_change": counts[end] - counts[start - 1]}
                for kind, counts in populations.items()
            },
        })
        start = end + 1
    return phases


class _Ecology:
    def __init__(self, core, entities):
        self.core = core
        self.initial_energy = core.total_energy
        self.free_qi = [int(core.qi.sum())]
        self.populations = {kind: [] for kind in GROUPS}
        self._count(entities)
        self.kinds = {entity["id"]: entity["kind"] for entity in entities}
        self.events = Counter()
        self.deaths = defaultdict(Counter)
        self.kills = defaultdict(Counter)
        self.births = defaultdict(Counter)
        self.creations = Counter()
        self.breakthroughs = Counter()
        self.terrain = defaultdict(Counter)

    def _count(self, entities):
        population = Counter(entity["kind"] for entity in entities)
        population.update(entity["realm"] for entity in entities if "realm" in entity)
        for kind, counts in self.populations.items():
            counts.append(population[kind])

    def record(self, frame):
        if frame["total_energy"] != self.initial_energy:
            raise RuntimeError(f"Qi changed at core tick {frame['t']}")
        if frame["t"] != len(self.free_qi) - 1:
            raise RuntimeError("Ecology record missed a core tick")
        self.free_qi.append(int(self.core.qi.sum()))
        self._count(frame["entities"])
        current = {entity["id"]: entity["kind"] for entity in frame["entities"]}

        def kind(entity_id):
            return self.kinds.get(entity_id, current.get(entity_id, "unknown"))

        for event in frame["events"]:
            event_type = event["type"]
            self.events[event_type] += 1
            if event_type in ("birth", "qi_born"):
                self.kinds[event["id"]] = event["kind"]
                self.births[event_type][event["kind"]] += 1
            elif event_type == "heaven_create":
                self.kinds.update(dict.fromkeys(event["ids"], event["kind"]))
                self.creations[event["kind"]] += len(event["ids"])
            elif event_type == "awaken":
                self.kinds[event["id"]] = "cultivator"
            elif event_type in ("death", "tree_fall"):
                self.deaths[event.get("kind") or kind(event["id"])][event["cause"]] += 1
            elif event_type == "kill":
                self.kills[kind(event["killer_id"])][kind(event["target_id"])] += 1
            elif event_type == "breakthrough":
                self.breakthroughs[f"{event['from']}->{event['to']}"] += 1
        for change in frame["terrain_changes"]:
            transition = f"{TERRAIN[change['from']]}->{TERRAIN[change['to']]}"
            self.terrain[change["cause"]][transition] += 1
        self.kinds = current

    def report(self):
        return {
            "trajectory": {"tick": list(range(len(self.free_qi))), "population": self.populations,
                           "free_qi": self.free_qi},
            "presence": {kind: _presence(counts) for kind, counts in self.populations.items()},
            "predator_with_herbivore_ticks": sum(p > 0 and h > 0 for p, h in
                                                 zip(self.populations["predator"][1:],
                                                     self.populations["herbivore"][1:], strict=True)),
            "phases": _phases(self.populations),
            "event_counts": dict(self.events),
            "births_by_source_and_kind": dict(self.births),
            "created_by_kind": dict(self.creations),
            "deaths_by_kind_and_cause": dict(self.deaths),
            "kills_by_attacker_and_victim_kind": dict(self.kills),
            "breakthroughs_by_transition": dict(self.breakthroughs),
            "terrain_changes_by_cause_and_transition": dict(self.terrain),
        }


@contextmanager
def _replay_stream(path):
    if path is None:
        yield None
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / path.name
        with staged.open("wb") as stream:
            yield stream
        staged.replace(path)


def replay_episode(env, policy, seed, *, replay_path=None):
    """Run a policy(env, observation, info) -> action ID using HeavenEnv's rewards and masks.

    The trajectory's tick 0 describes reset; tick N describes the state after
    N core steps. A replay contains the original core header and tick records,
    which instead number the first applied action as t=0.
    """
    obs, info = env.reset(seed=seed)
    core = env.core
    ecology = _Ecology(core, env.entities)
    actions, reward, weighted = [], Counter(), Counter()
    powers, costs, creation_costs, placements = Counter(), Counter(), Counter(), Counter()
    updates, reversals, absent_updates = Counter(), Counter(), Counter()
    previous_update = None
    invalid_actions = zero_cost_interventions = 0
    path = Path(replay_path) if replay_path is not None else None
    core_step = core.step

    with _replay_stream(path) as stream:
        if stream is not None:
            stream.write(core.json_line(core.header()))

        def record_step(action=None):
            frame = core_step(action)
            ecology.record(frame)
            if stream is not None:
                stream.write(core.json_line(frame))
            return frame

        terminated = truncated = False
        while not (terminated or truncated):
            start = core.tick
            mask = info["action_mask"].copy()
            action_id = index(policy(env, obs, info))
            valid = bool(env.action_space.contains(action_id) and mask[action_id])
            requested = env.actions[action_id] if valid else env.actions[0]
            release = {}
            if requested["type"] == "create_species" and requested["kind"] == "predator":
                prey_distances = _prey_distances(env)
                distances = _release_distances(core, requested["region"], prey_distances)
                placement = _release_placement(distances, prey_distances)
                placements[placement] += 1
                release = {"predator_release_distances": distances, "predator_release_placement": placement}
            before = {kind: counts[-1] for kind, counts in ecology.populations.items()}
            presets = core.blueprints.profiles.copy() if core.blueprints is not None else {}
            core.step = record_step
            try:
                obs, step_reward, terminated, truncated, info = env.step(action_id)
            finally:
                del core.step

            applied = info["applied_action"]
            action_type = applied["type"]
            cost = info["intervention_energy"]
            powers[action_type] += 1
            costs[action_type] += cost
            invalid_actions += info["invalid_action"]
            zero_cost_interventions += action_type != "none" and cost == 0
            if action_type == "create_species":
                creation_costs[applied["kind"]] += cost
            if action_type == "modify_blueprint":
                kind, preset = applied["kind"], applied["preset"]
                updates[kind] += 1
                if not before[kind]:
                    absent_updates[kind] += 1
                if previous_update == (kind, preset, presets[kind]):
                    reversals[kind] += 1
                previous_update = kind, presets[kind], preset
            else:
                previous_update = None
            reward.update(info["reward_components"])
            weighted.update(info["weighted_reward"])
            actions.append({"tick": start, "end_tick": core.tick, "requested_action_id": action_id,
                            "mask_valid_actions": int(mask.sum()), "requested_action_valid": valid,
                            "applied_action": applied, "intervention_energy": cost, "reward": step_reward,
                            "reward_components": info["reward_components"], **release})

    return {"seed": int(seed), "return": sum(step["reward"] for step in actions), "steps": len(actions),
            "ticks": core.tick, "collapsed": terminated, "truncated": truncated,
            "reward_components": dict(reward), "weighted_reward": dict(weighted),
            "total_energy": ecology.initial_energy, "qi_conserved_every_tick": True,
            "final_population": {kind: counts[-1] for kind, counts in ecology.populations.items()},
            "interventions": len(actions) - powers["none"], "invalid_actions": invalid_actions,
            "intervention_energy": sum(costs.values()),
            "budget": {"actions_by_type": dict(powers), "intervention_energy_by_type": dict(costs),
                       "creation_energy_by_kind": dict(creation_costs),
                       "predator_releases_by_placement": dict(placements),
                       "zero_cost_interventions": zero_cost_interventions,
                       "blueprint_updates_by_kind": dict(updates), "blueprint_reversals_by_kind": dict(reversals),
                       "blueprint_updates_during_absence_by_kind": dict(absent_updates)},
            "actions": actions, "ecology": ecology.report(), "replay_path": str(path) if path else None}
