"""Headless qi and terrain simulation."""

import json
import platform
from dataclasses import InitVar, asdict, dataclass, replace

import numpy as np

from .trees import TreeRules, Trees
from .remains import Remains
from .herbivores import HerbivoreRules, Herbivores
from .cultivators import CultivatorConfig, Cultivators
from .predators import PredatorRules, Predators
from .blueprints import Blueprints, MAX_INT64, PRESETS
from .navigation import ground_passage
from .utility import UtilityAI
from .weather import ValleyWeather
from .relief import Relief
from .terrain_brush import brush_geometry

TERRAIN_TARGETS = {'grass': 0, 'water': 1, 'mountain': 2, 'vein': 3}

CORE_VERSION = "1.0.0"
MELEE_CORE_VERSION = "1.1.0"
BLUEPRINT_CORE_VERSION = "1.3.0"
UTILITY_CORE_VERSION = "1.4.0"



@dataclass(frozen=True)
class TerrainRules:
    capacities: tuple[int, int, int, int] = (1, 2, 3, 4)
    water_high: int = 160
    water_low: int = 30
    vein_high: int = 300
    vein_low: int = 100
    dwell: int = 10
    intervention_fee: int = 16
    decision_interval: int = 10
    keyframe_interval: int = 10
    smooth_fee_percent: int = 10
    creation_count: int = 3
    creation_threshold: int = 3
    creation_fee: int = 12
    melee_range: int = 0
    blueprint_fee: InitVar[int] = 0  # Older scenarios used a positive fee to enable blueprints.
    blueprints_enabled: bool = False
    utility_ai_enabled: bool = False
    remains_enabled: bool = False
    heaven_lockout_loss: bool = False
    relocation_enabled: bool = False

    weather_enabled: bool = False

    def __post_init__(self, blueprint_fee):
        if type(self.weather_enabled) is not bool:
            raise ValueError("weather_enabled must be a boolean")
        if len(self.capacities) != 4:
            raise ValueError("Each terrain code needs one capacity")
        grass, *others = self.capacities
        if type(grass) is not int or not 1 <= grass < 2**31 or any(
            type(c) is not int or not grass < c < 2**31 for c in others
        ):
            raise ValueError("Invalid terrain capacities")
        object.__setattr__(self, "capacities", tuple(self.capacities))
        for name, value in asdict(self).items():
            if name not in ("capacities", "blueprints_enabled", "utility_ai_enabled", "remains_enabled", "heaven_lockout_loss", "relocation_enabled", "weather_enabled") and (
                type(value) is not int or not 0 <= value < 2**63
            ):
                raise ValueError(f"Invalid {name}")
        if type(self.blueprints_enabled) is not bool:
            raise ValueError("blueprints_enabled must be a boolean")
        if type(self.utility_ai_enabled) is not bool:
            raise ValueError("utility_ai_enabled must be a boolean")
        if type(self.relocation_enabled) is not bool:
            raise ValueError("relocation_enabled must be a boolean")
        if type(self.heaven_lockout_loss) is not bool:
            raise ValueError("heaven_lockout_loss must be a boolean")
        if type(self.remains_enabled) is not bool:
            raise ValueError("remains_enabled must be a boolean")
        if type(blueprint_fee) is not int or not 0 <= blueprint_fee < 2**63:
            raise ValueError("Invalid blueprint_fee")
        if blueprint_fee:
            object.__setattr__(self, "blueprints_enabled", True)
        if min(self.dwell, self.intervention_fee, self.decision_interval, self.keyframe_interval) == 0:
            raise ValueError("Dwell, fee and intervals must be positive")
        if self.water_low > self.water_high or self.vein_low > self.vein_high:
            raise ValueError("Low thresholds must be at most high thresholds")
        if not 1 <= self.smooth_fee_percent <= 100:
            raise ValueError("Smoothing fee must be between 1 and 100 percent")
        if min(self.creation_count, self.creation_threshold, self.creation_fee) == 0:
            raise ValueError("Creation count, threshold and fee must be positive")
        if self.melee_range not in (0, 1):
            raise ValueError("Melee range must be zero or one")


def _integer_grid(values, maximum):
    array = np.asarray(values, dtype=object)
    if array.ndim != 2 or not array.size:
        raise ValueError("Expected a nonempty rectangular grid")
    if any(
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or not 0 <= int(value) <= maximum
        for value in array.flat
    ):
        raise ValueError("Grid contains an invalid integer")
    return array.astype(np.int64, order="C")


class GridCore:
    relief = None  # Saved worlds from before elevation use flat navigation.
    blueprints = None

    def __init__(self, terrain, qi, *, seed: int, rules: TerrainRules | None = None,
                 trees: TreeRules | None = None, herbivores: HerbivoreRules | None = None,
                 predators: PredatorRules | None = None,
                 cultivators: CultivatorConfig | None = None, elevation=None):
        self.rules = rules or TerrainRules()
        if cultivators is not None and cultivators.mortal_food_only and (
            not cultivators.mortal_ecology or not self.rules.utility_ai_enabled
        ):
            raise ValueError("Food-only mortals require mortal ecology and Utility AI")
        self.terrain = _integer_grid(terrain, 3)
        self.qi = _integer_grid(qi, 2**63 - 1)
        if self.terrain.shape != self.qi.shape:
            raise ValueError("Terrain and qi grid shapes must match")
        self._initial_energy = sum(map(int, self.qi.flat))
        if self._initial_energy >= 2**63:
            raise ValueError("Total energy exceeds int64")
        if type(seed) is not int or seed < 0:
            raise ValueError("Expected a nonnegative integer seed")
        self.seed = seed
        self.utility = UtilityAI(seed) if self.rules.utility_ai_enabled else None
        self.world_rng, self.agent_rng, self.event_rng = (
            np.random.default_rng(child) for child in np.random.SeedSequence(seed).spawn(3)
        )
        self.terminal_reason = None
        self.tick = 0
        self._initial_terrain = self.terrain.ravel().tolist()
        self._initial_qi = self.qi.ravel().tolist()
        if herbivores is not None and trees is None:
            raise ValueError("Herbivores require the tree layer")
        if predators is not None and herbivores is None:
            raise ValueError("Predators require the herbivore layer")
        self._next_entity_id = 1
        allocate_id = self._allocate_id
        if trees is not None and cultivators is not None and cultivators.mortal_food_only and not trees.food_capacity:
            trees = replace(trees, food_capacity=trees.capacity)
        self._trees = Trees(self.qi, self.terrain, trees, allocate_id) if trees is not None else None
        self.weather = ValleyWeather(self.qi.shape, seed) if self.rules.weather_enabled else None
        if self.utility:
            self.utility.weather = self.weather
        if self._trees is not None:
            self._trees.weather = self.weather
        self._herbivores = (
            Herbivores(self.qi, self.terrain, herbivores, allocate_id) if herbivores is not None else None
        )
        self._predators = (
            Predators(self.qi, self.terrain, predators, allocate_id) if predators is not None else None
        )
        self._animals = tuple(group for group in (self._herbivores, self._predators) if group is not None)
        for group in self._animals:
            group.weather = self.weather
            group.canopy_ids = self._trees.ids
            group.trees = self._trees
        if self._trees is not None and self._trees.soil is not None:
            for group in self._animals:
                if group.rules.food_limited:
                    group.establish_founders(self._trees)
        self._cultivators = (
            Cultivators(self.qi, self.terrain, cultivators, allocate_id) if cultivators is not None else None
        )
        if self._cultivators:
            self._cultivators.weather = self.weather
        if self.weather and self._cultivators and self._trees and self._trees.soil is not None:
            from .crops import Crops
            self.weather.crops = Crops()
        if cultivators and cultivators.settlement_resources:
            from .settlement_resources import SettlementResources
            if not (self.utility and self._cultivators.civ and cultivators.mortal_ecology and cultivators.village_food_growth
                    and self._trees and self._trees.soil is not None and self._trees.food is not None):
                raise ValueError("Settlement resources require utility AI, civilization, farms and soil-backed trees")
            self._cultivators.resources = SettlementResources(self._cultivators,self._trees,self.terrain,seed)
        self.remains = Remains(self.qi.shape) if self.rules.remains_enabled else None
        if self.remains is not None:
            for group in (self._trees, *self._animals, self._cultivators):
                if group is not None:
                    group.remains = self.remains
        for group in (self._predators, self._cultivators):
            if group is not None:
                group.melee_range = self.rules.melee_range
        if self.rules.blueprints_enabled:
            kinds = [group.kind for group in self._animals]
            if self._trees is not None:
                kinds.insert(0, "tree")
            if self._cultivators is not None and self._cultivators.config.mortal_ecology:
                kinds.append("mortal")
                if self._cultivators.config.awaken_per_million:
                    kinds.append("cultivator")
            self.blueprints = Blueprints(kinds)
            for group in (self._trees, *self._animals, self._cultivators):
                if group is not None:
                    group.blueprints = self.blueprints
            if self._trees is not None:
                self._trees.capacities = np.full_like(self.qi, self._trees.rules.capacity)
        self._under_vein = np.where(self.terrain == 3, 2, self.terrain)
        self._streak = np.zeros_like(self.terrain)
        self._candidate = self.terrain.copy()
        self._capacities = np.array(self.rules.capacities, dtype=np.int64)
        self.relief = None
        if elevation is not None:
            heights = _integer_grid(elevation, 2)
            if heights.shape != self.terrain.shape:
                raise ValueError("Elevation must match the terrain dimensions")
            self.relief = Relief(heights)
            if self._trees is not None:
                self.relief.refresh_trunks(self._trees.ids)
            for system in (*self._animals, self._cultivators, self.utility):
                if system is not None:
                    system.relief = self.relief
            if self._cultivators:
                self._cultivators.skirmish.relief = self.relief
                if self._cultivators.resources:
                    self._cultivators.resources.relief = self.relief
        self._flow = np.zeros_like(self.qi)
        self._currents = []
        self._brush = None

    def _allocate_id(self):
        entity_id = self._next_entity_id
        self._next_entity_id += 1
        return entity_id

    @property
    def version(self):
        if self.weather:
            return "2.11.0"
        if self.relief:
            return "2.9.0"
        if self._cultivators and self._cultivators.resources:
            return "2.8.2"
        if self.rules.relocation_enabled:
            return "2.7.0"
        if self.rules.heaven_lockout_loss:
            return "2.6.0"
        if self._cultivators is not None and self._cultivators.config.gather_range > 1:
            return "2.5.0"
        if self._trees is not None and self._trees.soil is not None:
            return "2.4.0"
        if self.remains is not None:
            return "2.2.0"
        if self._trees is not None and self._trees.rules.lifespan is None:
            return "2.1.0"
        if self._cultivators is not None and self._cultivators.config.civilization_enabled:
            return "2.0.0"
        if self.utility is not None:
            return UTILITY_CORE_VERSION
        if self.blueprints is not None:
            return BLUEPRINT_CORE_VERSION
        return MELEE_CORE_VERSION if self.rules.melee_range else CORE_VERSION

    @property
    def total_energy(self):
        tree_energy = int(self._trees.energy.sum()) if self._trees is not None else 0
        animal_energy = sum(group.population.total_energy for group in self._animals)
        people_energy = (
            self._cultivators.people.total_energy
            + (self._cultivators.resources.energy if self._cultivators.resources else 0)
            + sum(shot["mana"] for shot in self._cultivators.skirmish.shots)
            + sum(cloud["remaining"] for cloud in self._cultivators.active_trials.values())
            + sum(energy for _, energy in self._cultivators.sects.values())
            if self._cultivators is not None else 0
        )
        dead_energy = self.remains.total_energy if self.remains is not None else 0
        return int(self.qi.sum()) + tree_energy + animal_energy + people_energy + dead_energy + (self.weather.storm_qi if self.weather else 0)

    def _diffuse(self, passing=None):
        capacity = self._capacities[self.terrain]
        quotient, remainder = np.divmod(self.qi, capacity)
        divisor = self.weather.qi_flow_divisor if self.weather else 8
        delta = self._flow
        delta.fill(0)
        outgoing = np.zeros_like(delta) if passing else None
        for a, b in (
            (np.s_[:, :-1], np.s_[:, 1:]),
            (np.s_[:-1, :], np.s_[1:, :]),
        ):
            whole = quotient[a] - quotient[b]
            fractional = remainder[a] * capacity[b] - remainder[b] * capacity[a]
            # Truncate the magnitude of the exact pressure difference at the current mixing rate.
            forward = whole >= 0
            magnitude = np.abs(whole)
            borrow = np.where(forward, fractional < 0, fractional > 0) & (magnitude > 0)
            transfer = (magnitude - borrow) // divisor
            transfer = np.where(forward, transfer, -transfer)
            if outgoing is not None:
                outgoing[a] += np.maximum(transfer, 0)
                outgoing[b] += np.maximum(-transfer, 0)
            delta[a] -= transfer
            delta[b] += transfer
        if passing:
            for cell, lanes in passing.items():
                self._disperse_current(lanes, int(outgoing[cell]), int(self.qi[cell]))
        self.qi += delta

    def _change(self, y, x, target, cause):
        previous = int(self.terrain[y, x])
        if target == 3:
            self._under_vein[y, x] = previous
        if self.weather and previous != target:
            self.weather.ice[y,x] = 0
        self.terrain[y, x] = target
        self._streak[y, x] = 0
        self._candidate[y, x] = target
        return {"x": int(x), "y": int(y), "from": previous, "to": int(target), "cause": cause}

    def _natural_changes(self):
        terrain = self.terrain
        water = terrain == 1
        adjacent = np.zeros_like(water)
        adjacent[:, :-1] |= water[:, 1:]
        adjacent[:, 1:] |= water[:, :-1]
        adjacent[:-1, :] |= water[1:, :]
        adjacent[1:, :] |= water[:-1, :]
        target = terrain.copy()
        target[(terrain == 0) & adjacent & (self.qi > self.rules.water_high)] = 1
        target[water & (self.qi < self.rules.water_low)] = 0
        target[(water | (terrain == 2)) & (self.qi > self.rules.vein_high)] = 3
        weaken = (terrain == 3) & (self.qi < self.rules.vein_low)
        target[weaken] = self._under_vein[weaken]
        pending = target != terrain
        self._streak = np.where(pending, np.where(target == self._candidate, self._streak + 1, 1), 0)
        self._candidate = target
        return [self._change(y, x, target[y, x], "natural")
                for y, x in np.argwhere(self._streak >= self.rules.dwell)]

    def _region(self, action):
        if self.tick % self.rules.decision_interval:
            raise ValueError("Action unavailable on this tick")
        region = action.get("region")
        if not isinstance(region, (list, tuple)) or len(region) != 4 or any(type(v) is not int for v in region):
            raise ValueError("Expected a region [x, y, width, height]")
        x, y, w, h = region
        height, width = self.qi.shape
        if min(x, y) < 0 or min(w, h) < 1 or x + w > width or y + h > height:
            raise ValueError("Region outside grid")
        return x, y, w, h

    def _intervene(self, action):
        if not action or (action.get("type") == "none" and action.get("region") is None):
            return {"type": "none", "region": None}, []
        target = action.get("target")
        if action.get("type") != "change_terrain" or target not in TERRAIN_TARGETS:
            raise ValueError("Unknown terrain target")
        x, y, w, h = region = self._region(action)
        path = action.get("path")
        if path is not None:
            if not isinstance(path,(list,tuple)) or len(path) not in (2,3) or not all(
                isinstance(p,(list,tuple)) and len(p)==2 and all(type(n) is int for n in p) for p in path
            ):
                raise ValueError("Expected two or three brush path coordinates")
            path = tuple(map(tuple,path))
        points, radius, contacts = brush_geometry(region,path)
        local_qi = self.qi[y:y+h, x:x+w]
        fee = self.rules.intervention_fee
        if not any(self._can_paint(r,c,target) for r,c,_ in contacts) or int(local_qi.sum()) < fee:
            raise ValueError("Terrain stroke needs a different terrain and enough regional qi")
        self._take(local_qi, fee)
        self._spread(fee)
        self._brush = (self.tick, min(4,self.rules.decision_interval), target, points, radius, contacts)
        selected = {"type": "change_terrain", "region": list(region), "target": target}
        if path:
            selected["path"] = list(map(list,path))
        return selected, []

    def _can_paint(self,r,c,target):
        return self.terrain[r,c] != TERRAIN_TARGETS[target] or (
            self.relief is not None and target != "vein" and self.relief.heights[r,c] != (2 if target == "mountain" else 0)
        )

    def _advance_brush(self):
        if self._brush is None:
            return [], None
        start,duration,target,points,radius,contacts = self._brush
        step = self.tick-start
        first, last = step/duration, (step+1)/duration
        changes = []
        tile = TERRAIN_TARGETS[target]
        for r,c,arrival in contacts:
            if (step and arrival <= first) or arrival > last or not self._can_paint(r,c,target):
                continue
            change = self._change(r,c,tile,"heaven")
            if self.relief and target != "vein":
                height = 2 if target == "mountain" else 0
                if self.relief.heights[r,c] != height:
                    self.relief.set_height(r,c,height)
                    change["height"] = height
            changes.append(change)
        if step+1 == duration:
            self._brush = None
        return changes, dict(points=points,radius=radius,first=first,last=last,target=target)

    @staticmethod
    def _take(local_qi, amount):
        remaining = amount
        for row in local_qi:
            for index, energy in enumerate(row):
                debit = min(remaining, int(energy))
                row[index] -= debit
                remaining -= debit
                if remaining == 0:
                    break
            if remaining == 0:
                return

    def _spread(self, amount):
        share, extra = divmod(amount, self.qi.size)
        self.qi += share
        self.qi.ravel()[:extra] += 1

    def _smooth(self, region):
        x, y, w, h = region
        local = self.qi[y:y+h, x:x+w]
        total = int(local.sum())
        if not total:
            raise ValueError("Smoothing requires regional qi")
        fee = max(1, total * self.rules.smooth_fee_percent // 100)
        self._take(local, fee)
        lanes = self._plan_current(local, x, y, self.tick)
        self._spread(fee)
        self._currents.extend(lanes)
        return dict(cast=self.tick, fee=fee, qi_planned=sum(lane["amount"] for lane in lanes))

    @staticmethod
    def _plan_current(local, x, y, cast):
        # Plan the redistribution before the independent fee rebate hits the map.
        lanes = []
        share, extra = divmod(int(local.sum()), local.size)
        target = np.full(local.shape, share, dtype=local.dtype)
        target.flat[:extra] += 1
        delta = target - local
        donors = [(x+int(c), y+int(r), -int(delta[r, c])) for r, c in zip(*np.where(delta < 0))]
        index = 0
        stock = donors[0][2] if donors else 0
        for r, c in zip(*np.where(delta > 0)):
            dest = (x+int(c), y+int(r))
            demand = int(delta[r, c])
            while demand:
                sx, sy, _ = donors[index]
                amount = min(stock, demand)
                lanes.append(dict(cast=cast, source=(sx,sy), cell=(sx,sy), dest=dest,
                                  step=0, length=max(abs(dest[0]-sx), abs(dest[1]-sy)), amount=amount))
                stock -= amount
                demand -= amount
                if stock == 0:
                    index += 1
                    if index < len(donors):
                        stock = donors[index][2]
        return lanes

    @staticmethod
    def _current_cell(lane, step):
        sx, sy = lane["source"]
        tx, ty = lane["dest"]
        return (sx+round((tx-sx)*step/lane["length"]), sy+round((ty-sy)*step/lane["length"]))

    @staticmethod
    def _disperse_current(lanes, withdrawn, stock):
        if not withdrawn or not stock:
            return
        moving = sum(lane["amount"] for lane, _, _ in lanes)
        lost = min(moving, (min(stock, moving)*withdrawn + stock//2)//stock)
        for lane, event, _ in lanes:
            amount = min(lost, lane["amount"])
            lane["amount"] -= amount
            event["qi_dispersed"] += amount
            lost -= amount
            if not lost:
                break

    def _advance_currents(self):
        """Move ambient qi one neighbour per tick using the stock before any arrivals."""
        arrivals = []
        events = {}
        passing = {}
        for lane in self._currents:
            cast = lane["cast"]
            event = events.setdefault(cast, dict(type="qi_transport", cast=cast, routes=[], qi_sent=0,
                qi_gain_at_depleted_trees=0, qi_landed=0, qi_dispersed=0, qi_to_body=0, qi_to_storm=0, qi_in_transit=0))
            x,y = lane["cell"]
            amount = min(lane["amount"], int(self.qi[y,x]))
            if lane["step"]:
                event["qi_dispersed"] += lane["amount"] - amount
            else:
                event["qi_sent"] += amount
            lane["amount"] = amount
            lane["step"] += 1
            if not amount:
                continue
            self.qi[y,x] -= amount
            at = self._current_cell(lane, lane["step"])
            trees = self._trees
            if trees is not None and trees.soil is not None and trees.food is not None:
                for (cx,cy), flux in (((x,y), -amount), (at, amount)):
                    if (trees.ids[cy,cx] and trees.food[cy,cx] < .6 * trees.rules.food_capacity
                            and trees.soil[cy,cx] > 0 and trees.rest_until[cy,cx] <= trees.soil_turn):
                        event["qi_gain_at_depleted_trees"] += flux
            arrivals.append((at, amount))
            segment = dict(source=[x,y], dest=list(at), mass=amount, taps=[])
            event["routes"].append(segment)
            lane["cell"] = at
            if at == lane["dest"]:
                event["qi_landed"] += amount
            else:
                passing.setdefault((at[1],at[0]), []).append((lane, event, segment))
        for (x,y), amount in arrivals:
            self.qi[y,x] += amount
        self._currents = [lane for lane in self._currents if lane["amount"] and lane["cell"] != lane["dest"]]
        return events, passing

    def _village_support_load(self, region, target):
        """Plan a finite local delivery without claiming food during mask evaluation."""
        config = self._cultivators.config
        capacity = 3 * config.village_food_growth
        if self._trees is None or self._trees.soil is None:
            return capacity, []
        x, y, w, h = region
        row, col = target
        # Use the same five-cell sight radius as mortal food searches, clipped to the chosen region.
        radius = 5
        cells = sorted((abs(r-row) + abs(c-col), r, c)
                       for r in range(max(y, row-radius), min(y+h, row+radius+1))
                       for c in range(max(x, col-radius), min(x+w, col+radius+1))
                       if abs(r-row) + abs(c-col) <= radius)
        load, amount = [], 0
        for _, r, c in cells:
            fallen = self.remains.available("forage", r, c) if self.remains is not None else 0
            ripe = int(self._trees.food[r,c]) if self._trees.food is not None and self._trees.ids[r,c] else 0
            for kind, available in (("fallen", fallen), ("fruit", ripe)):
                take = min(available, capacity - amount)
                if take:
                    load.append((kind, r, c, take))
                    amount += take
                if amount == capacity:
                    return amount, load
        return (amount, load) if amount >= min(capacity, config.mortal_forage) else (0, [])

    def _move_entity(self, region, entity_id, target):
        x, y, w, h = region
        if type(entity_id) is not int or not isinstance(target, (list, tuple)) or len(target) != 2:
            raise ValueError("Move requires a living mobile entity and a landing cell")
        tx, ty = target
        if (type(tx) is not int or type(ty) is not int or not x <= tx < x+w or not y <= ty < y+h
                or self.terrain[ty, tx] == 1):
            raise ValueError("Landing cell must be dry and inside the destination region")
        actor = None
        for group in self._animals:
            if entity_id in group.population:
                actor, kind = group.population[entity_id], group.kind
                break
        if self._cultivators is not None and entity_id in self._cultivators.people:
            actor = self._cultivators.people[entity_id]
            kind = "mortal" if actor.realm is None else "cultivator"
        if actor is None or (actor.x, actor.y) == (tx, ty):
            raise ValueError("Move requires a mobile entity at a different cell")
        local = self.qi[y:y+h, x:x+w]
        fee = self.rules.intervention_fee
        if int(local.sum()) < fee:
            raise ValueError("Not enough regional qi for relocation")
        origin = [actor.x, actor.y]
        self._take(local, fee)
        self._spread(fee)
        actor.x, actor.y = tx, ty
        return dict(type="entity_moved", entity_id=entity_id, kind=kind,
                    origin=origin, target=[tx, ty], fee=fee)

    def _support_village(self, region):
        x, y, w, h = region
        local = self.qi[y:y+h, x:x+w]
        target = self._cultivators.village_food_target(region)
        fee = self.rules.intervention_fee
        if target is None or int(local.sum()) < fee:
            raise ValueError("Village support requires a village low on food and enough regional qi")
        amount, load = self._village_support_load(region, target)
        if not amount:
            raise ValueError("Village support requires at least one local food ration")
        self._take(local, fee)
        self._spread(fee)
        for kind, row, col, take in load:
            if kind == "fruit":
                self._trees.harvest((row, col), take)
            else:
                _, released_qi = self.remains.take("forage", row, col, take)
                if self._cultivators.resources:
                    self._cultivators.resources.sites[target].food_qi += released_qi
                else:
                    self.qi[row, col] += released_qi
        if self._cultivators.resources:
            self._cultivators.resources.food_in += amount
        self._cultivators.village_food[target] += amount
        row, col = target
        return {"type": "village_support", "x": col, "y": row, "food_added": amount, "fee": fee,
                "sources": [[x, y, taken] for _, y, x, taken in load]}

    def _create(self, region, kind):
        groups = {group.kind: group for group in self._animals}
        x, y, w, h = region
        available = self.terrain[y:y+h, x:x+w] != 1
        if not isinstance(kind, str):
            raise ValueError("Expected a species name")
        if kind == "tree" and self._trees is not None:
            group = self._trees
            population = int(np.count_nonzero(group.ids))
            available &= group.ids[y:y+h, x:x+w] == 0
            if group.blocked is not None:
                available &= ~group.blocked[y:y+h,x:x+w]
            energy = group.birth_energy
            create = group._spawn
        elif kind in groups:
            group = groups[kind]
            population = len(group.population)
            energy = group.birth_energy
            create = group.create
        elif kind == "mortal" and self._cultivators is not None and self._cultivators.config.mortal_ecology:
            group = self._cultivators
            population = sum(person.realm is None for person in group.people.values())
            energy = group.birth_energy
            create = group.create
        else:
            raise ValueError("Species creation is unavailable")
        cells = np.argwhere(available)
        local = self.qi[y:y+h, x:x+w]
        count = self.rules.creation_count
        fee = self.rules.creation_fee
        if (population >= self.rules.creation_threshold or not len(cells)
                or (kind == "tree" and len(cells) < count) or int(local.sum()) < count * energy + fee):
            raise ValueError("Species creation requires a depleted population, space and regional qi")
        self._take(local, count * energy + fee)
        self._spread(fee)
        if self._trees is not None and self._trees.soil is not None and kind in ("mortal", "herbivore", "predator"):
            # The power names a district. Release into habitat within it rather
            # than always using the first three dry cells in its top-left corner.
            nearby_food = self._trees.food.copy() if self._trees.food is not None else np.zeros_like(self.qi)
            nearby_food += self.remains.forage if self.remains is not None else 0
            if kind == "predator":
                nearby_food.fill(0)
                for prey in self._herbivores.population.values():
                    nearby_food[prey.y, prey.x] += 1
                if self.remains is not None:
                    nearby_food += self.remains.meat
            if kind == "mortal":
                for pos, stock in self._cultivators.village_food.items():
                    nearby_food[pos] += stock
            scores = []
            for dy, dx in cells:
                cy, cx = y + dy, x + dx
                patch = nearby_food[max(0,cy-2):cy+3, max(0,cx-2):cx+3]
                scores.append(int(patch.sum()))
            cells = cells[np.argsort(-np.asarray(scores), kind="stable")]
        ids = []
        for index in range(count):
            dy, dx = cells[index % len(cells)]
            ids.append(create(y + int(dy), x + int(dx)))
        return {"type": "heaven_create", "kind": kind, "ids": ids, "region": list(region)}

    def _modify_blueprint(self, region, kind, preset):
        if (self.blueprints is None or not isinstance(kind, str) or kind not in self.blueprints.profiles
                or not isinstance(preset, str) or preset not in PRESETS or self.blueprints.profiles[kind] == preset):
            raise ValueError("Blueprint action requires a species and a different valid preset")
        previous = self.blueprints.profiles[kind]
        self.blueprints.profiles[kind] = preset
        return {"type": "blueprint_update", "kind": kind, "from": previous, "to": preset,
                "fee": 0, "region": list(region)}

    def trace_utility(self, entity_id=None):
        """Include decisions for one entity in tick records, or disable tracing with None."""
        if self.utility is None:
            raise ValueError("Utility tracing requires utility_ai_enabled")
        if entity_id is not None and (type(entity_id) is not int or entity_id < 1):
            raise ValueError("Expected a positive entity ID")
        self.utility.debug_entity_id = entity_id

    def _guide_entity(self, entity_id, target):
        if self.utility is None or self.tick % self.rules.decision_interval:
            raise ValueError("Guidance requires utility_ai_enabled and a decision tick")
        if type(entity_id) is not int:
            raise ValueError("Guidance requires a living mobile entity")
        people = self._cultivators
        person = people.people[entity_id] if people is not None and entity_id in people.people else None
        mobile_person = person is not None and (person.realm is not None or people.config.mortal_ecology)
        if not mobile_person and not any(entity_id in group.population for group in self._animals):
            raise ValueError("Guidance requires a living mobile entity")
        if not isinstance(target, (list, tuple)) or len(target) != 2 or any(type(v) is not int for v in target):
            raise ValueError("Guidance requires a target [x, y] on a dry cell")
        x, y = target
        height, width = self.terrain.shape
        if not (0 <= x < width and 0 <= y < height and self.terrain[y, x] != 1):
            raise ValueError("Guidance requires a target [x, y] on a dry cell")
        expires_at = self.tick + self.rules.decision_interval
        self.utility.guide(entity_id, (y, x), expires_at=expires_at)
        return {"type": "entity_guided", "entity_id": entity_id, "target": [x, y], "expires_at": expires_at}

    def _apply_power(self, action):
        struck = None
        events = []
        if action and action.get("type") == "guide_entity":
            event = self._guide_entity(action.get("entity_id"), action.get("target"))
            events.append(event)
            action = {"type": "guide_entity", "entity_id": event["entity_id"], "target": event["target"]}
            changes = []
        elif action and action.get("type") == "modify_blueprint":
            region = self._region(action)
            kind, preset = action.get("kind"), action.get("preset")
            events.append(self._modify_blueprint(region, kind, preset))
            action, changes = {"type": "modify_blueprint", "kind": kind, "preset": preset, "region": list(region)}, []
        elif action and action.get("type") == "create_species":
            region = self._region(action)
            kind = action.get("kind")
            events.append(self._create(region, kind))
            action, changes = {"type": "create_species", "kind": kind, "region": list(region)}, []
        elif self.weather and action and action.get("type") in ("change_weather", "call_rain"):
            kind = "rain" if action["type"] == "call_rain" else action.get("target")
            height, width = self.qi.shape
            region = [0, 0, width, height]
            self._region(dict(region=region))
            fee = self.rules.intervention_fee
            if not self.weather.allowed(kind, self.tick):
                raise ValueError("This weather cannot form in the current season")
            if kind == self.weather.front or int(self.qi.sum()) < fee:
                raise ValueError("Weather change requires a different sky and enough qi")
            self._take(self.qi, fee)
            self._spread(fee)
            self.weather.start(kind, self.tick, "heaven")
            action, changes = dict(type="change_weather", target=kind, region=region), []
            events.append(dict(type="weather_changed", target=kind, fee=fee))
        elif action and action.get("type") == "smooth_qi":
            region = self._region(action)
            effect = self._smooth(region)
            action, changes = {"type": "smooth_qi", "region": list(region)}, []
            events.append(action | effect)
        elif self.rules.relocation_enabled and action and action.get("type") == "move_entity":
            region = self._region(action)
            events.append(self._move_entity(region, action.get("entity_id"), action.get("target")))
            changes = []
        elif self._cultivators is not None and action and action.get("type") == "support_village":
            region = self._region(action)
            events.append(self._support_village(region))
            action, changes = {"type": "support_village", "region": list(region)}, []
        elif self._cultivators is not None and action and action.get("type") == "tribulation":
            region = self._region(action)
            requested_id = action.get("entity_id")
            struck, events = self._cultivators.tribulation(self.qi, region, requested_id)
            action, changes = {"type": "tribulation", "region": list(region)}, []
            if requested_id is not None:
                action["entity_id"] = struck
        else:
            action, changes = self._intervene(action)
        return action, changes, events, struck

    def step(self, action=None, *, companion=None):
        if self.terminal_reason:
            raise RuntimeError(f"Simulation ended: {self.terminal_reason}")
        if action is not None and not isinstance(action, dict):
            raise ValueError("Expected an action mapping")
        if companion is not None:
            if not action or not isinstance(companion, dict) or companion.get("type") not in ("support_village", "move_entity", "smooth_qi"):
                raise ValueError("Expected a regional companion power")
            x, y, w, h = self._region(action)
            other_x, other_y, other_w, other_h = self._region(companion)
            if (x < other_x + other_w and other_x < x + w
                    and y < other_y + other_h and other_y < y + h):
                raise ValueError("Simultaneous powers require separate regions")
            if action["type"] == companion["type"] == "smooth_qi" or (
                action["type"] == companion["type"] == "move_entity" and action.get("entity_id") == companion.get("entity_id")
            ):
                raise ValueError("Conflicting simultaneous targets")
        action, changes, events, struck = self._apply_power(action)
        casts = []
        if companion is not None:
            casts.append(dict(action=action, events=list(events)))
            try:
                secondary, extra_changes, effects, _ = self._apply_power(companion)
            except ValueError as error:
                events.append(dict(type="companion_skipped", reason=str(error)))
            else:
                casts.append(dict(action=secondary, events=effects))
                changes.extend(extra_changes)
                events.extend(effects)
        if self.weather:
            self.weather.advance(self.tick, self.qi, self.terrain)
            trees = self._trees
            if hasattr(self.weather, "crops"):
                self.weather.crops.advance(self._cultivators, self.weather, self.terrain, trees.soil)
            if trees is not None and hasattr(trees, "scorch_until"):
                burning = self.weather.rain & (trees.scorch_until > trees.soil_turn)
                for y, x in zip(*np.nonzero(burning)):
                    events.append(dict(type="rain_quenched", x=int(x), y=int(y)))
                # Preserve recovery from the damage already dealt to the crown.
                trees.scorch_until[burning] = trees.soil_turn
        painted, brush = self._advance_brush()
        changes.extend(painted)
        transport, passing = self._advance_currents()
        def sample_field(cell, amount, kind, key, person, stock, cloud_amount=0):
            # Passive attribution of an ordinary withdrawal from mixed air.
            lanes = passing.get(cell, ())
            moving = sum(lane["amount"] for lane, _, _ in lanes)
            total = amount + cloud_amount
            if not moving or not total:
                return
            take = min(moving, (total * min(stock, moving) + stock//2) // stock)
            cloud_credit, remainder = divmod(take * cloud_amount, total)
            cloud_credit += int((self.tick + key + sum(cell)) % total < remainder)
            for lane, event, segment in lanes:
                used = min(take, lane["amount"])
                storm = min(used, cloud_credit)
                for receiver, credit in ((kind, used-storm), ("storm", storm)):
                    if credit:
                        event["qi_to_"+receiver] += credit
                        segment["taps"].append(dict(kind=receiver, id=key, at=list(lane["cell"]),
                                                    target=[person.x,person.y], amount=credit))
                lane["amount"] -= used
                cloud_credit -= storm
                take -= used
                if not take:
                    break
        if self.utility is not None:
            self.utility.begin_tick(self.tick)
        if self.remains is not None:
            if self.weather and self.weather.kind in self.weather.storm_seasons:
                events.extend(self.remains.blow(self.weather, self.qi.shape))
            self.remains.advance(self.qi, self.weather)
        if self._trees is not None:
            events.extend(self._trees.flood(self.qi, self.terrain))
        for group in self._animals:
            events.extend(group.flood(self.qi, self.terrain))
        if self._cultivators is not None:
            events.extend(self._cultivators.flood(self.qi, self.terrain))
        self._diffuse(passing)
        field_before_ecology = {cell: int(self.qi[cell]) for cell in passing}
        changes.extend(self._natural_changes())
        if self.weather and self.utility:
            self.weather.refresh_routes(self.terrain)
        entities = []
        if self._trees is not None:
            events.extend(self._trees.flood(self.qi, self.terrain))
            events.extend(self._trees.tick(self.qi, self.terrain, self.event_rng))
            if self.relief:
                self.relief.refresh_trunks(self._trees.ids)
            groups = self._animals if self.utility is None else reversed(self._animals)
            prepared = bool((self.rules.melee_range or self.utility is not None) and self._predators is not None)
            acted_predators = ()
            if self._predators is not None:
                events.extend(self._predators.flood(self.qi, self.terrain))
                if prepared:
                    events.extend(self._herbivores.flood(self.qi, self.terrain))
                    if self._cultivators is not None:
                        events.extend(self._cultivators.flood(self.qi, self.terrain))
                    events.extend(self._herbivores.upkeep(self.qi))
                    events.extend(self._predators.upkeep(self.qi))
                    if self.utility is None:
                        strikes, acted_predators = self._predators.strike_before_flee(self.qi, self._herbivores)
                        events.extend(strikes)
            for group in groups:
                if group is self._herbivores and not prepared:
                    events.extend(group.flood(self.qi, self.terrain))
                if group is self._predators:
                    food = (self._herbivores, self._cultivators)
                    threats, acted = (), acted_predators
                else:
                    food = self._trees
                    predators = () if self._predators is None else self._predators.population.values()
                    threats = tuple((animal.y, animal.x) for animal in predators)
                    acted = ()
                if self._cultivators and (self._cultivators.skirmish.shots or getattr(self._cultivators.skirmish, "thunder", ())):
                    fleeing = set(acted)
                    for key, animal in group.population.items():
                        alarm = self._cultivators.skirmish.flee(ground_passage(self.terrain, self.weather if self.utility else None), key, animal)
                        if alarm:
                            fleeing.add(key)
                            events.append(alarm)
                    acted = fleeing
                events.extend(group.tick(self.qi, self.terrain, food, self.event_rng, threats,
                                         prepared=prepared, acted=acted, utility=self.utility))
        for cell, stock in field_before_ecology.items():
            self._disperse_current(passing[cell], max(0, stock-int(self.qi[cell])), stock)
        if self._cultivators is not None:
            events.extend(self._cultivators.flood(self.qi, self.terrain))
            if self._cultivators.yao:
                events.extend(self._cultivators.update_domains(self.terrain))
            self._cultivators.sample_field = sample_field if passing else None
            events.extend(self._cultivators.tick(self.qi, self.terrain, self.event_rng, struck,
                                                 self._trees, self._herbivores, self._predators, utility=self.utility))
            self._cultivators.sample_field = None
            entities.extend(self._cultivators.entities())
        if self._cultivators is not None:
            flashes = []
            for strike in tuple(events):
                if strike["type"] not in ("tribulation_strike", "trial_bolt"):
                    continue
                strength = strike.get("charge", strike.get("bolt", 0))
                if strength > 0:
                    flashes.append(((strike["y"], strike["x"]), min(5, 1 + strength // 8)))
                if self._trees is not None and not strike.get("blocked", False):
                    if self.weather and self.weather.rain[strike["y"], strike["x"]]:
                        strength //= 2
                    events.extend(self._trees.scorch(strike["x"], strike["y"], strength))
            # All local witnesses respond on their next turn, independent of actor order.
            self._cultivators.skirmish.thunder = tuple(flashes)
        if self._trees is not None:
            entities.extend(self._trees.entities())
        for group in self._animals:
            if group.rules.food_limited:
                events.extend(group.settle_mana(self.qi))
            entities.extend(group.entities())
        for lane in self._currents:
            transport[lane["cast"]]["qi_in_transit"] += lane["amount"]
        if self.weather and hasattr(self.weather, "crops"):
            events.extend(self.weather.crops.events)
            self.weather.crops.events.clear()
        events.extend(transport.values())
        entities.sort(key=lambda entity: entity["id"])
        total = self.total_energy
        if total != self._initial_energy or np.any(self.qi < 0):
            raise RuntimeError(f"Qi invariant failed at tick {self.tick}")
        record = {
            "type": "tick", "t": self.tick, "total_energy": total,
            "action": action, "terrain_changes": changes, "entities": entities, "events": events,
        }
        if self._cultivators and self._cultivators.resources:
            resources = self._cultivators.resources
            if resources.roads:
                roads = resources.roads
                record["roads"] = [[x,y,1] for (y,x),n in roads.wear.items() if n >= 6]
                record["roads"].extend([x,y,2] for y,x in sorted(roads.paved))
            if not self.tick or self.tick % self.rules.keyframe_interval == 0:
                record["stone_deposits"] = [[int(x),int(y),int(resources.stone[y,x])]
                                             for y,x in resources.deposit_cells]
            record["resource_piles"] = [dict(x=x,y=y,items={k:n for k,n in pile.items() if n})
                                        for (y,x),pile in resources.piles.items() if any(pile.values())]
        if self.weather:
            record["weather"] = self.weather.snapshot(self.tick)
        if brush:
            record["terrain_brush"] = brush
        if casts:
            record["casts"] = casts
        if self.remains is not None:
            record["remains"] = self.remains.records()
        if self.blueprints is not None:
            record["blueprints"] = self.blueprints.profiles.copy()
        if self.utility is not None:
            self.utility.finish_tick({entity["id"] for entity in entities})
            record["guidance"] = self.utility.guidance()
            if self.utility.debug_entity_id is not None:
                record["utility_debug"] = self.utility.trace
        if self.rules.heaven_lockout_loss and self._cultivators is not None and total > 0 and not self.qi.any():
            held = sum(p.energy for p in self._cultivators.people.values() if p.realm is not None)
            if held == total:
                self.terminal_reason = "qi_locked_in_cultivators"
                record["terminal_reason"] = self.terminal_reason
                events.append({"type": "heaven_defeat", "free_qi": 0, "cultivator_qi": held})
        if self.terminal_reason or self.tick % self.rules.keyframe_interval == 0:
            qi_total = int(self.qi.sum())
            record["layers"] = {
                "qi": self.qi.ravel().tolist(),
                "flow": self._flow.ravel().tolist(),
                "heaven": (self.qi - qi_total // self.qi.size).ravel().tolist(),
            }
            if self._trees is not None:
                ecology = self._trees.energy.copy()
                for group in self._animals:
                    for animal in group.population.values():
                        ecology[animal.y, animal.x] += animal.energy
                if self._cultivators is not None:
                    for person in self._cultivators.people.values():
                        if person.realm is None:
                            ecology[person.y, person.x] += person.energy
                record["layers"]["ecology"] = ecology.ravel().tolist()
                if self._trees.soil is not None and self._trees.food is not None:
                    forage = self._trees.food
                    if self.remains is not None:
                        forage = forage + self.remains.forage
                    record["layers"]["forage"] = forage.ravel().tolist()
            if self._cultivators is not None:
                density = np.zeros_like(self.qi)
                for person in self._cultivators.people.values():
                    if person.realm is not None:
                        density[person.y, person.x] += 1
                record["layers"]["cultivators"] = density.ravel().tolist()
        self.tick += 1
        return record

    def header(self):
        h, w = self.qi.shape
        terrain_rules = asdict(self.rules)
        if not self.rules.weather_enabled:
            del terrain_rules["weather_enabled"]
        if not self.rules.relocation_enabled:
            del terrain_rules["relocation_enabled"]
        if not self.rules.heaven_lockout_loss:
            del terrain_rules["heaven_lockout_loss"]
        if not self.rules.remains_enabled:
            del terrain_rules["remains_enabled"]
        if not self.rules.melee_range:
            del terrain_rules["melee_range"]
        if self.blueprints is None:
            del terrain_rules["blueprints_enabled"]
        if self.utility is None:
            del terrain_rules["utility_ai_enabled"]
        header = {
            "type": "header", "schema_version": "1.1", "grid": {"w": w, "h": h},
            "seed": self.seed, "checkpoint": None, "run_id": None,
            "terrain": self._initial_terrain.copy(), "initial_qi": self._initial_qi.copy(),
            "terrain_rules": terrain_rules,
            "decision_interval": self.rules.decision_interval,
            "keyframe_interval": self.rules.keyframe_interval,
            "env_spec": {"env_version": self.version, "layers": ["qi", "flow", "heaven"],
                         "actions": ["none", "change_terrain", "smooth_qi"],
                         "entity_kinds": [], "realms": [], "tribes": []},
            "lib_versions": {"python": platform.python_version(), "numpy": np.__version__},
            "layer_ranges": {"qi": [0, max(1, self._initial_energy)],
                             "flow": [-max(1, self._initial_energy), max(1, self._initial_energy)],
                             "heaven": [-max(1, self._initial_energy), max(1, self._initial_energy)]},
        }
        if self.weather:
            header["env_spec"]["actions"].append("change_weather")
        if self._trees is not None:
            header["tree_rules"] = asdict(self._trees.rules)
            if self._trees.soil is None:
                del header["tree_rules"]["soil_fertility"]
            if not self._trees.rules.food_capacity:
                del header["tree_rules"]["food_capacity"]
            header["env_spec"]["actions"].append("create_species")
            header["env_spec"]["layers"].append("ecology")
            if self._trees.soil is not None and self._trees.food is not None:
                header["env_spec"]["layers"].append("forage")
                # Fallen foliage can share a cell with a newly rooted tree.
                header["layer_ranges"]["forage"] = [0, MAX_INT64 if self.remains is not None
                                                    else self._trees.rules.food_capacity]
            header["env_spec"]["entity_kinds"].append("tree")
            header["layer_ranges"]["ecology"] = [0, self._trees.rules.capacity]
            if self.blueprints is not None:
                header["layer_ranges"]["ecology"] = [0, min(MAX_INT64, self._trees.rules.capacity + 4)]
        if self.blueprints is not None:
            header["env_spec"]["actions"].append("modify_blueprint")
            header["blueprint_presets"] = list(PRESETS)
        if self.utility is not None:
            header["env_spec"]["actions"].append("guide_entity")
        for group in self._animals:
            animal_rules = asdict(group.rules)
            for option in ("explore_when_alone", "herding", "contact_strike", "goap_enabled", "food_limited"):
                if not animal_rules.get(option):
                    animal_rules.pop(option, None)
            header[f"{group.kind}_rules"] = animal_rules
            header["env_spec"]["entity_kinds"].append(group.kind)
            header["layer_ranges"]["ecology"] = [0, max(1, self._initial_energy)]
        if self.rules.relocation_enabled:
            header["env_spec"]["actions"].append("move_entity")
        if self._cultivators is not None:
            header["cultivator_config"] = asdict(self._cultivators.config)
            if not self._cultivators.config.village_siting:
                del header["cultivator_config"]["village_siting"]
            if not self._cultivators.config.village_housing:
                del header["cultivator_config"]["village_housing"]
            if not self._cultivators.config.village_roads:
                del header["cultivator_config"]["village_roads"]
            if not self._cultivators.resources:
                del header["cultivator_config"]["settlement_resources"]
            if not self._cultivators.config.initial_yao:
                del header["cultivator_config"]["initial_yao"]
            if self._cultivators.config.gather_range == 1:
                del header["cultivator_config"]["gather_range"]
            if not self._cultivators.config.goap_enabled:
                del header["cultivator_config"]["goap_enabled"]
            if not self._cultivators.config.civilization_enabled:
                del header["cultivator_config"]["civilization_enabled"]
            if not self._cultivators.config.mortal_food_only:
                del header["cultivator_config"]["mortal_food_only"]
            if self._cultivators.config.mortal_birth_satiety is None:
                del header["cultivator_config"]["mortal_birth_satiety"]
            if not self._cultivators.config.cultivator_mana_only:
                del header["cultivator_config"]["cultivator_mana_only"]
                del header["cultivator_config"]["cultivator_mana_grace_ticks"]
            if not self._cultivators.config.mortal_passive_mana:
                del header["cultivator_config"]["mortal_passive_mana"]
                del header["cultivator_config"]["mortal_mana_grace_ticks"]
            if not self._cultivators.config.village_food_growth:
                del header["cultivator_config"]["village_food_growth"]
            if self._cultivators.config.mortal_initial_satiety is None:
                del header["cultivator_config"]["mortal_initial_satiety"]
            header["env_spec"]["actions"].append("tribulation")
            if self._cultivators.config.village_food_growth:
                header["env_spec"]["actions"].append("support_village")
            header["env_spec"]["entity_kinds"].extend(["mortal", "cultivator"])
            if self._cultivators.config.mortal_ecology:
                if self._cultivators.config.villages_enabled:
                    header["env_spec"]["entity_kinds"].append("village")
                if self._cultivators.config.sects_enabled:
                    header["env_spec"]["entity_kinds"].append("sect")
                if self._trees is None:
                    header["env_spec"]["actions"].append("create_species")
            header["env_spec"]["realms"] = ["qi_refining", "foundation", "golden_core"]
            header["env_spec"]["tribes"] = ["heaven"]
            if self._cultivators.config.civilization_enabled:
                header["env_spec"]["factions"] = ["commoner", "righteous", "demonic"]
            header["env_spec"]["layers"].append("cultivators")
            header["layer_ranges"]["cultivators"] = [0, max(1, self._initial_energy)]
            if self._trees is not None:
                header["layer_ranges"]["ecology"] = [0, max(1, self._initial_energy)]
        if self.relief:
            header["elevation"] = self.relief.heights.ravel().tolist()
        return header

    @staticmethod
    def json_line(record):
        return (json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
