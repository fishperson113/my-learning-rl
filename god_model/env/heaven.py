"""Gymnasium decision loop over the frozen Thiên Đạo simulation."""

from collections import Counter, deque
from copy import deepcopy

import gymnasium as gym
import numpy as np

from god_model.core import CORE_VERSION
from god_model.core.blueprints import BLUEPRINT_SPECIES, PRESETS
from .scenario import build_world
from god_model.core.grid import TERRAIN_TARGETS
from god_model.core.terrain_brush import brush_geometry


ENV_VERSION = "1.0.0"
SPECIES = ("tree", "herbivore", "predator", "mortal")
REALMS = ("qi_refining", "foundation", "golden_core")
TERRAIN = ("grass", "water", "mountain", "vein")
LAYERS = (*TERRAIN, "qi", "flow", *SPECIES, *REALMS, "village", "sect", "heaven")
ECOLOGY_LAYERS = ("plant_food", "mortal_satiety", "mortal_hungry", "mortal_mana",
                  "cultivator_mana", "mana_depletion")
VILLAGE_WEIGHTS = {"food_security": 1.0, "intervention_frequency": -0.03}
WEIGHTS = {"diversity": 1.0, "flow": 0.25, "concentration": -0.5,
           "extinction": -1.0, "intervention": -0.25}


class HeavenEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, scenario, *, region_size=None, max_steps=100, collapse_steps=5, weights=None):
        if region_size is None:
            region_size = 12 if scenario.get("generator") in ("idle-valley-v1", "idle-valley-v2", "resource-valley-v1", "resource-valley-v2", "stewardship-valley-v1") else 3
        if any(type(value) is not int or value <= 0 for value in (region_size, max_steps, collapse_steps)):
            raise ValueError("Region size and episode limits must be positive integers")
        self.scenario = deepcopy(scenario)
        self.max_steps, self.collapse_steps = max_steps, collapse_steps
        core = build_world(self.scenario, seed=0)
        self.core_version = core.version
        self.smooth_fee_percent = core.rules.smooth_fee_percent
        enabled = core.blueprints is not None
        self.env_version = "1.2.0" if enabled else ENV_VERSION
        self.layers = (*LAYERS, *(f"blueprint_{kind}" for kind in BLUEPRINT_SPECIES)) if enabled else LAYERS
        cultivators = core._cultivators
        self.village_food_growth = cultivators.config.village_food_growth if cultivators is not None else 0
        default_weights = WEIGHTS | (VILLAGE_WEIGHTS if self.village_food_growth else {})
        self.resource_budget = core._trees is not None and core._trees.soil is not None
        if self.resource_budget:
            default_weights = default_weights | {"guild_viability": 1.25, "forage_coverage": .35}
        self.observe_civic_harm = self.resource_budget and cultivators is not None and cultivators.config.civilization_enabled
        if self.observe_civic_harm:
            default_weights = default_weights | {"civilian_harm": -0.35, "unwitnessed_strike": -1.5}
        self.weights = default_weights | (weights or {})
        if self.weights.keys() != default_weights.keys() or not all(np.isfinite(list(self.weights.values()))):
            raise ValueError("Invalid reward weights")
        self.observe_ecology = (
            (core._trees is not None and core._trees.food is not None)
            or (cultivators is not None and (cultivators.config.mortal_food_only or cultivators.config.cultivator_mana_only))
        )
        if self.observe_ecology:
            self.env_version = "1.5.0"
            self.layers = (*self.layers, *ECOLOGY_LAYERS)
        if self.village_food_growth:
            self.env_version = "1.6.0"
            self.layers = (*self.layers, "village_food")
        self.civilization = cultivators is not None and cultivators.config.civilization_enabled
        if self.civilization:
            self.env_version = "2.0.0"
            self.layers = (*self.layers, "righteous", "demonic", "damaged_site", "food_in_transit")
        if core.remains is not None:
            self.env_version = "2.2.0"
            self.layers = (*self.layers, "carrion_food", "fallen_forage", "soil_humus")
        if self.resource_budget:
            self.env_version = "2.4.0"
            self.layers = (*self.layers, "soil_nutrients", "browse_recovery", "grazer_trend", "wolf_trend", "mortal_trend")
        if self.observe_civic_harm:
            self.env_version = "2.5.0"
            self.layers = (*self.layers, "strike_target_harm")
        height, width = core.qi.shape
        self.shape = height, width
        self.interval = core.rules.decision_interval
        self.regions = [(x, y, min(region_size, width - x), min(region_size, height - y))
                        for y in range(0, height, region_size) for x in range(0, width, region_size)]
        kinds = [("tribulation", {}), ("smooth_qi", {}),
                 *(("create_species", {"kind": kind}) for kind in SPECIES),
                 *(("change_terrain", {"target": target}) for target in ("water", "mountain"))]
        if enabled:
            kinds.extend(("modify_blueprint", {"kind": kind, "preset": preset})
                         for kind in BLUEPRINT_SPECIES for preset in PRESETS)
        if core.rules.relocation_enabled:
            kinds.extend(("move_entity", {"kind": kind}) for kind in ("mortal","cultivator","herbivore","predator"))
        if self.village_food_growth:
            kinds.append(("support_village", {}))
        kinds.extend(("change_terrain", {"target": target}) for target in ("grass","vein"))
        if core.weather:
            self.env_version = "2.9.0"
            self.layers = (*self.layers, "daylight", "soil_moisture", "rain", "scorched", "temperature", "snowpack",
                           "leaf_potential", "root_temperature", "storm_intensity", *core.weather.seasons, *("sky_" + k for k in core.weather.kinds))
        self.actions = [{"type": "none", "region": None}]
        self.actions.extend({"type": kind, "region": list(region), **parameters}
                            for kind, parameters in kinds for region in self.regions)
        if core.weather:
            self.actions.extend(dict(type="change_weather", target=k, region=[0,0,width,height]) for k in core.weather.kinds)
        self.action_space = gym.spaces.Discrete(len(self.actions))
        self.observation_space = gym.spaces.Box(-1.0, 1.0, (len(self.layers), height, width), np.float32)
        self.core = None
        self._done = True

    def environment_spec(self):
        return {"env_version": getattr(self, "env_version", ENV_VERSION),
                "core_version": getattr(self, "core_version", CORE_VERSION),
                "layers": list(getattr(self, "layers", LAYERS)),
                "shape": list(self.shape), "actions": deepcopy(self.actions),
                "ticks_per_step": self.interval, "max_steps": self.max_steps,
                "collapse_steps": self.collapse_steps, "weights": dict(self.weights),
                "scenario": deepcopy(self.scenario)}

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.episode_seed = int(seed if seed is not None else self.np_random.integers(2**63))
        self.core = build_world(self.scenario, seed=self.episode_seed)
        self._mask_cache = None
        self.energy_scale = max(1, self.core.total_energy)
        self.entities = [entity for group in (
            self.core._trees, *self.core._animals, self.core._cultivators
        ) if group is not None for entity in group.entities()]
        self.populations = self._population()
        self.recent_harm = deque(maxlen=3)
        self.field_draws = deque(maxlen=3 * self.interval)
        if self.resource_budget and self.core._cultivators:
            self.core._cultivators.trace_gathering = True
        self.recent_counts = deque([self.populations], maxlen=5)
        self.decisions = self.empty_steps = 0
        self._done = False
        return self._observation(), self._info()

    def _population(self):
        return Counter(entity.get("realm", entity["kind"]) for entity in self.entities)

    def _observation(self):
        obs = np.zeros(self.observation_space.shape, dtype=np.float32)
        for index in range(len(TERRAIN)):
            obs[index] = self.core.terrain == index
        obs[LAYERS.index("qi")] = self.core.qi.astype(np.float64) / self.energy_scale
        obs[LAYERS.index("flow")] = self.core._flow.astype(np.float64) / self.energy_scale
        positions = {name: index for index, name in enumerate(LAYERS)}
        for entity in self.entities:
            kind = entity.get("realm", entity["kind"])
            obs[positions[kind], entity["y"], entity["x"]] += 1
        if self.observe_ecology:
            self._observe_ecology(obs, obs[positions["mortal"]])
        # A bounded density transform preserves differences above one entity per cell.
        density = obs[LAYERS.index("tree"):LAYERS.index("heaven")]
        density /= 1 + density
        mean = int(self.core.qi.sum()) // self.core.qi.size
        obs[LAYERS.index("heaven")] = (self.core.qi - mean).astype(np.float64) / self.energy_scale
        if self.core.blueprints is not None:
            for index, kind in enumerate(BLUEPRINT_SPECIES, len(LAYERS)):
                obs[index].fill(self.core.blueprints.resilient(kind))
        if self.civilization:
            aligned = self.layers.index("righteous")
            for entity in self.entities:
                pos = entity["y"], entity["x"]
                faction = entity.get("faction")
                if faction in ("righteous", "demonic"):
                    obs[aligned + (faction == "demonic")][pos] += 1
                if entity.get("state") == "damaged":
                    obs[aligned + 2][pos] = 1
                if entity.get("cargo"):
                    obs[aligned + 3][pos] += entity["cargo"]
            civic = obs[aligned:]
            civic[[0, 1, 3]] /= 1 + civic[[0, 1, 3]]
        if self.core.remains is not None:
            meat = self.core.remains.meat.astype(np.float64)
            obs[self.layers.index("carrion_food")] = meat / (1 + meat)
            forage = self.core.remains.forage.astype(np.float64)
            obs[self.layers.index("fallen_forage")] = forage / (1 + forage)
            obs[self.layers.index("soil_humus")] = np.minimum(self.core.remains.humus,32) / 32
        if self.core._trees is not None and self.core._trees.soil is not None:
            obs[self.layers.index("soil_nutrients")] = self.core._trees.soil / 32
            trees = self.core._trees
            obs[self.layers.index("browse_recovery")] = np.clip((trees.rest_until - trees.soil_turn) / 12, 0, 1)
            for species, layer in (("herbivore", "grazer_trend"), ("predator", "wolf_trend"), ("mortal", "mortal_trend")):
                then, now = self.recent_counts[0][species], self.populations[species]
                obs[self.layers.index(layer)].fill((now - then) / max(1, now + then))
        if self.observe_civic_harm and self.recent_harm:
            harm = sum(self.recent_harm, Counter())
            if harm:
                alerts = obs[self.layers.index("strike_target_harm")]
                for region in self.regions:
                    target = self.core._cultivators.tribulation_target(region)
                    if target and harm[target[0]]:
                        key, person = target
                        alerts[person.y, person.x] = min(harm[key], 3) / 3
        if self.core.weather:
            weather = self.core.weather
            obs[self.layers.index("daylight")].fill(weather.daylight)
            obs[self.layers.index("soil_moisture")] = weather.wet / 8
            obs[self.layers.index("rain")] = weather.rain
            obs[self.layers.index("storm_intensity")].fill(weather.strength)
            for name, value in ((weather.season, 1), ("sky_"+weather.kind, 1),
                                ("temperature", weather.temperature/50), ("snowpack", weather.snowpack/12)):
                obs[self.layers.index(name)].fill(value)
            trees = self.core._trees
            obs[self.layers.index("root_temperature")].fill(weather.soil_temperature/50)
            if trees is not None:
                obs[self.layers.index("leaf_potential")] = np.where(trees.ids == 0, 0,
                        np.where(trees.ids % 5 == 3, 1., weather.leaf_fraction))
            if trees is not None and hasattr(trees, "scorch_until"):
                obs[self.layers.index("scorched")] = trees.scorch_until > trees.soil_turn
        return obs

    def _observe_ecology(self, obs, mortal_counts):
        first = self.layers.index(ECOLOGY_LAYERS[0])
        food, satiety, hungry, mortal_mana, cultivator_mana, depletion = obs[first:first + len(ECOLOGY_LAYERS)]
        trees = self.core._trees
        if trees is not None and trees.food is not None:
            food[:] = trees.food / trees.rules.food_capacity
        population = self.core._cultivators
        if population is None:
            return
        config = population.config
        if self.village_food_growth:
            for pos, amount in population.village_food.items():
                obs[self.layers.index("village_food")][pos] = amount / (8 * self.village_food_growth)
        for entity in self.entities:
            kind = entity["kind"]
            if kind not in ("mortal", "cultivator"):
                continue
            pos = entity["y"], entity["x"]
            if kind == "mortal":
                mortal_mana[pos] += entity["energy"] / self.energy_scale
                if "satiety" in entity:
                    satiety[pos] += entity["satiety"] / population._mortal_satiety_limit
                    hungry[pos] += entity["satiety"] <= 3 * config.metabolism
                grace = config.mortal_mana_grace_ticks
            else:
                cultivator_mana[pos] += entity["energy"] / self.energy_scale
                grace = config.cultivator_mana_grace_ticks
            depletion[pos] = max(depletion[pos], entity.get("mana_empty_ticks", 0) / grace)
        np.divide(satiety, mortal_counts, out=satiety, where=mortal_counts > 0)
        hungry /= 1 + hungry
        np.minimum(mortal_mana, 1, out=mortal_mana)
        np.minimum(cultivator_mana, 1, out=cultivator_mana)

    def _creation_energy(self, kind):
        if kind == "tree" and self.core._trees is not None:
            return self.core._trees.birth_energy
        for group in self.core._animals:
            if group.kind == kind:
                return group.birth_energy
        if kind == "mortal" and self.core._cultivators is not None and self.core._cultivators.config.mortal_ecology:
            return self.core._cultivators.birth_energy
        return None

    def action_masks(self):
        if self.core is None:
            raise gym.error.ResetNeeded("Call reset before requesting the action mask")
        cached = getattr(self, "_mask_cache", None)
        if cached is not None and cached[0] == self.core.tick:
            return cached[1].copy()
        rules = self.core.rules
        mask = np.zeros(self.action_space.n, dtype=np.bool_)
        mask[0] = True
        if self.core.terminal_reason:
            return mask
        self._moves = {}
        mobiles = {}
        if rules.relocation_enabled:
            for e in self.entities:
                if e["kind"] in ("mortal","cultivator","herbivore","predator"):
                    mobiles.setdefault(e["kind"], []).append(e)
        region_stats = {}
        brush_tiles = {}
        for x, y, w, h in self.regions:
            cells = self.core.terrain[y:y+h, x:x+w]
            region = (x,y,w,h)
            contacts = brush_geometry(region)[2]
            brush_tiles[region] = {target for target in TERRAIN_TARGETS
                                   if any(self.core._can_paint(r,c,target) for r,c,_ in contacts)}
            energy = int(self.core.qi[y:y+h, x:x+w].sum())
            has_target = any(e["kind"] == "cultivator" and x <= e["x"] < x+w and y <= e["y"] < y+h
                             for e in self.entities)
            if mobiles and energy >= rules.intervention_fee:
                dry_y, dry_x = np.nonzero(cells != 1)
                if dry_x.size:
                    closest = np.argmin(abs(2*dry_x-w+1) + abs(2*dry_y-h+1))
                    tx, ty = x+int(dry_x[closest]), y+int(dry_y[closest])
                    for species, actors in mobiles.items():
                        candidates = (e for e in actors if (e["x"],e["y"]) != (tx,ty))
                        source = min(candidates, default=None, key=lambda e: (
                            abs(e["x"]-tx)+abs(e["y"]-ty), e["id"]))
                        if source:
                            self._moves[(species,(x,y,w,h))] = (source["id"],[tx,ty])
            free_trees = 0
            if self.core._trees is not None:
                free_trees = int(np.count_nonzero((cells != 1) & (self.core._trees.ids[y:y+h, x:x+w] == 0)))
            region_stats[x, y, w, h] = (energy, np.any(cells == 0), np.any(cells != 1), has_target, free_trees)
        for index, action in enumerate(self.actions[1:], 1):
            if action["type"] == "change_weather":
                mask[index] = self.core.qi.sum() >= rules.intervention_fee and self.core.weather.front != action["target"] and self.core.weather.allowed(action["target"], self.core.tick)
                continue
            energy, grass, dry, target, tree_slots = region_stats[tuple(action["region"])]
            kind = action["type"]
            if kind == "tribulation":
                mask[index] = target and energy >= self.core._cultivators.config.strike
            elif kind == "smooth_qi":
                mask[index] = energy > 0
            elif kind == "change_terrain":
                mask[index] = action["target"] in brush_tiles[tuple(action["region"])] and energy >= rules.intervention_fee
            elif kind == "modify_blueprint":
                profiles = self.core.blueprints.profiles
                species = action["kind"]
                mask[index] = species in profiles and profiles[species] != action["preset"]
            elif kind == "move_entity":
                mask[index] = (action["kind"],tuple(action["region"])) in self._moves
            elif kind == "support_village":
                if energy >= rules.intervention_fee:
                    village = self.core._cultivators.village_food_target(action["region"])
                    if village is not None:
                        amount, _ = self.core._village_support_load(action["region"], village)
                        mask[index] = amount > 0
            else:
                species = action["kind"]
                cost = self._creation_energy(species)
                space = tree_slots >= rules.creation_count if species == "tree" else dry
                mask[index] = (cost is not None and space and self.populations[species] < rules.creation_threshold
                               and energy >= cost * rules.creation_count + rules.creation_fee)
        self._mask_cache = (self.core.tick, mask)
        return mask.copy()

    def _cost(self, action):
        kind = action["type"]
        rules = self.core.rules
        if kind in ("change_terrain", "support_village", "move_entity", "change_weather", "call_rain"):
            return rules.intervention_fee
        if kind == "tribulation":
            return self.core._cultivators.config.strike
        if kind == "create_species":
            return rules.creation_count * self._creation_energy(action["kind"]) + rules.creation_fee
        if kind == "smooth_qi":
            x, y, w, h = action["region"]
            return max(1, int(self.core.qi[y:y+h, x:x+w].sum()) * rules.smooth_fee_percent // 100)
        return 0

    def _info(self):
        info = {"seed": self.episode_seed, "tick": self.core.tick,
                "env_version": getattr(self, "env_version", ENV_VERSION),
                "total_energy": self.core.total_energy, "population": dict(self.populations),
                "action_mask": self.action_masks()}
        people = self.core._cultivators
        if self.field_draws:
            info["field_pressure"] = self._field_pressure()
        if self.observe_civic_harm and people.config.breakthrough_trials:
            warnings = []
            for key, incidents in sum(self.recent_harm, Counter()).items():
                if key not in people.storms:
                    continue
                person = people.people[key]
                warnings.append(dict(id=key, x=person.x, y=person.y, incidents=incidents,
                                     reach=people.config.gather_range, next_realm=int(person.realm)))
            info["impending_trials"] = warnings
        return info

    def _field_pressure(self):
        """Attribute pressure to measured withdrawals, in simulation coordinates."""
        recent = list(self.field_draws)[-self.interval:]
        totals, turns = Counter(), Counter()
        drained = set()
        exhausted_by = set()
        active = set()
        for window in self.field_draws:
            for key, cells in window:
                for cell, _, empty in cells:
                    if empty:
                        drained.add(cell)
                        exhausted_by.add((key, cell))
        damaging = set()
        for window in recent:
            for key, cells in window:
                turns[key] += 1
                for cell, amount, _ in cells:
                    active.add(cell)
                    totals[key] += amount
                    if (key, cell) in exhausted_by and self.core._trees.ids[cell] and self.core._trees.drought[cell] >= self.core._trees.WILT:
                        damaging.add(key)
        still_drawing = {key for window in recent[-2:] for key, _ in window}
        offenders = sorted(key for key in damaging & still_drawing if turns[key] >= 3 and totals[key] >= 12)
        return dict(active=sorted(active), depleted=sorted(drained), offenders=offenders)

    def step(self, action, *, on_tick=None, companion=None, player_order=None):
        if self._done:
            raise gym.error.ResetNeeded("Call reset before stepping a new episode")
        if not self.action_space.contains(action):
            raise ValueError("Action outside the discrete space")
        invalid = not bool(self.action_masks()[action])
        chosen = self.actions[0 if invalid else action]
        if player_order is not None:
            if action != 0 or companion is not None:
                raise ValueError("A player order occupies the decision")
            chosen = player_order
        elif chosen["type"] == "move_entity":
            actor, target = self._moves[(chosen["kind"],tuple(chosen["region"]))]
            chosen = dict(chosen, entity_id=actor, target=target)
        secondary = None
        if companion is not None:
            if invalid or not self.action_space.contains(companion) or not self.action_masks()[companion]:
                raise ValueError("Unavailable companion or primary action")
            secondary = self.actions[companion]
            if secondary["type"] == "move_entity":
                actor, target = self._moves[(secondary["kind"],tuple(secondary["region"]))]
                secondary = dict(secondary, entity_id=actor, target=target)
        applied_count = int(chosen["type"] != "none")
        casts = []
        unwitnessed_strike = False
        if self.observe_civic_harm and chosen["type"] == "tribulation":
            candidate = self.core._cultivators.tribulation_target(chosen["region"],chosen.get("entity_id"))
            if candidate is None:
                raise ValueError("Tribulation requires a cultivator and enough regional qi")
            target, _ = candidate
            unwitnessed_strike = (not any(window[target] for window in self.recent_harm)
                                  and target not in self._field_pressure()["offenders"])
        cost = self._cost(chosen)
        previous = self.populations
        flows = 0
        events = Counter()
        intervention_effect = {}
        harm = Counter()
        transport_by_cast = {}
        cast_tick = self.core.tick
        if chosen["type"] == "smooth_qi":
            people = self.core._cultivators
            storms_at_cast = len(people.active_trials) if people is not None else 0
        for tick in range(self.interval):
            if tick == 0 and secondary is not None:
                record = self.core.step(chosen, companion=secondary)
                casts = record["casts"]
                if len(casts) > 1:
                    cost += casts[1]["events"][0]["fee"]
                    applied_count += 1
            else:
                record = self.core.step(chosen if tick == 0 else None)
            if self.resource_budget and self.core._cultivators:
                withdrawals = []
                for event in record["events"]:
                    if event["type"] == "qi_gather":
                        emptied = {tuple(cell) for cell in event["emptied"]}
                        cells = [((y,x), amount, (x,y) in emptied) for x,y,amount in event["sources"]]
                        withdrawals.append((event["id"], cells))
                self.field_draws.append(withdrawals)
            if on_tick is not None:
                on_tick(record)
            if tick == 0 and chosen["type"] in ("smooth_qi", "support_village"):
                intervention_effect = {key: record["events"][0][key] for key in ("qi_gain_at_depleted_trees", "food_added")
                                       if key in record["events"][0]}
            for event in record["events"]:
                if event["type"] != "qi_transport":
                    continue
                cast = event["cast"]
                flow = transport_by_cast.setdefault(cast, Counter())
                for name in ("qi_sent", "qi_landed", "qi_to_body", "qi_to_storm", "qi_dispersed",
                             "qi_gain_at_depleted_trees"):
                    flow[name] += event[name]
                flow["qi_in_transit"] = event["qi_in_transit"]
            if chosen["type"] == "smooth_qi":
                intervention_effect.update(transport_by_cast.get(cast_tick, {}))
                intervention_effect["active_trials_at_cast"] = storms_at_cast
            if self.observe_civic_harm:
                for event in record["events"]:
                    if event["type"] in ("village_burn", "demonic_drain"):
                        harm[event["attacker_id"]] += 1
                    if event["type"] == "cargo_dropped" and event["item"] == "food" and "threat_id" in event:
                        harm[event["threat_id"]] += 1
            if tick == 0 and chosen["type"] == "move_entity":
                intervention_effect = {key: record["events"][0][key] for key in ("entity_id","kind","origin","target")}
            if tick == 0 and chosen["type"] == "tribulation":
                intervention_effect = {"target_id": record["events"][0]["target_id"]}
            flows += int(self.core._flow.sum(where=self.core._flow > 0))
            events.update(event["type"] for event in record["events"])
            if self.core.terminal_reason:
                break
        self.recent_harm.append(harm)
        self.entities = record["entities"]
        self.populations = self._population()
        self.recent_counts.append(self.populations)
        self.decisions += 1
        self.empty_steps = self.empty_steps + 1 if not any(self.populations[name] for name in SPECIES) else 0
        terminated = self.core.terminal_reason is not None or self.empty_steps >= self.collapse_steps
        truncated = self.decisions >= self.max_steps and not terminated
        self._done = terminated or truncated
        qi = self.core.qi.astype(np.float64)
        raw = {
            "diversity": sum(self.populations[name] > 0 for name in (*SPECIES, *REALMS)) / 7,
            "flow": flows / (self.interval * self.energy_scale),
            "concentration": np.abs(qi - qi.mean()).sum().item() / (2 * self.energy_scale),
            "extinction": sum(previous[name] > 0 and self.populations[name] == 0 for name in SPECIES) / 4,
            "intervention": cost / self.energy_scale,
        }
        if self.village_food_growth:
            config = self.core._cultivators.config
            adequate = max(config.mortal_birth_satiety or config.mortal_birth_threshold // 2,
                           config.mortal_birth_energy // 2 + 1)
            food_coverage = sum(min(e["satiety"] / adequate, 1.0)
                                for e in self.entities if e["kind"] == "mortal")
            living = self.populations["mortal"]
            hunger_fraction = (living - food_coverage) / max(12, living)
            raw["food_security"] = food_coverage / (24 + food_coverage) - 0.15 * hunger_fraction
            raw["intervention_frequency"] = float(applied_count)
        if self.resource_budget:
            # Saturate once each guild has a small viable group; numbers above
            # these floors earn no additional population bonus.
            raw["guild_viability"] = min(1., self.populations["predator"] / 4,
                                         self.populations["herbivore"] / 12, self.populations["mortal"] / 8)
            demand = self.populations["herbivore"] + self.populations["mortal"]
            leaves = int(self.core._trees.food.sum()) if self.core._trees.food is not None else 0
            if self.core.remains is not None:
                leaves += int(self.core.remains.forage.sum())
            raw["forage_coverage"] = min(1., leaves / max(1, 5 * demand)) if demand else 0.
            if self.village_food_growth:
                raw["food_security"] = food_coverage / max(8, living)
        if self.observe_civic_harm:
            raw["civilian_harm"] = sum(harm.values())
            raw["unwitnessed_strike"] = float(unwitnessed_strike)
        weighted = {key: value * self.weights[key] for key, value in raw.items()}
        info = self._info() | {"reward_components": raw, "weighted_reward": weighted,
                              "invalid_action": invalid, "applied_action": deepcopy(chosen),
                              "intervention_energy": cost, "intervention_effect": intervention_effect, "events": dict(events)}
        if casts:
            info["casts"] = casts
        if transport_by_cast:
            info["qi_transport"] = {cast: dict(flow) for cast, flow in transport_by_cast.items()}
        if self.core.terminal_reason:
            info["terminal_reason"] = self.core.terminal_reason
        return self._observation(), float(sum(weighted.values())), terminated, truncated, info
