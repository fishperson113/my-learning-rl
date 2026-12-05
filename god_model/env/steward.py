"""Hand-authored Heaven decisions used as the reference policy for the valley."""
from collections import Counter

import numpy as np
from god_model.core.grid import GridCore
from god_model.core.cultivators import _gather_tiles, breakthrough_charge


POLICIES = {
    "full": None,
    "reserve_pack": None,
    "food_distress": None,
    "population": {"create_species", "modify_blueprint"},
    "resources": {"support_village", "smooth_qi", "move_entity"},
}


def regional_action(env, mask, power, scores, species=None):
    best_score, best = 0.0, 0
    for i in np.flatnonzero(mask):
        action = env.actions[i]
        if action["type"] != power or (species and action.get("kind") != species):
            continue
        x, y, w, h = action["region"]
        score = float(scores[y:y+h, x:x+w].sum())
        if score > best_score:
            best_score, best = score, int(i)
    return best


def _strengthen_trial(env, qi, mask, warnings):
    best_gain, selected = 0, 0
    for target in warnings:
        tx, ty = target["x"], target["y"]
        tiles = _gather_tiles(qi.shape, (ty, tx), target["reach"])
        available = sum(int(qi[cell]) for cell, _ in tiles)
        charge = breakthrough_charge(available, len(tiles), target["next_realm"])
        for i in np.flatnonzero(mask):
            action = env.actions[i]
            if action["type"] != "smooth_qi":
                continue
            x, y, w, h = action["region"]
            if not (x <= tx < x+w and y <= ty < y+h):
                continue
            total = int(qi[y:y+h, x:x+w].sum())
            fee = max(1, total * env.smooth_fee_percent // 100)
            # Estimate the field at the next beat from public tile densities.
            local = qi[y:y+h, x:x+w].astype(np.int64)
            GridCore._take(local, fee)
            for lane in GridCore._plan_current(local, 0, 0, 0):
                sx, sy = lane["source"]
                nx, ny = GridCore._current_cell(lane, 1)
                local[sy,sx] -= lane["amount"]
                local[ny,nx] += lane["amount"]
            change = sum(int(local[row-y,col-x])-int(qi[row,col]) for (row,col), _ in tiles
                         if x <= col < x+w and y <= row < y+h)
            gain = breakthrough_charge(available+change, len(tiles), target["next_realm"]) - charge
            if gain > best_gain:
                best_gain, selected = gain, int(i)
    return selected


def choose(env, obs, pop, mask, decision, last, uses, impending_trials=(), *, food_distress=False, field_pressure=None):
    def layer(name):
        return obs[env.layers.index(name)]

    def counts(name):
        density = layer(name)
        return density / np.maximum(1 - density, 1e-6)

    pressure = field_pressure or {}
    offenders = set(pressure.get("offenders", ()))
    if offenders and decision - last.get("tribulation", -3) >= 3:
        for index in np.flatnonzero(mask):
            option = env.actions[index]
            if option["type"] == "tribulation":
                target = env.core._cultivators.tribulation_target(option["region"])
                if target and target[0] in offenders:
                    return int(index), "stop_active_field_exhaustion"
    if pressure.get("active"):
        mask = mask.copy()
        active = set(pressure["active"])
        for index in np.flatnonzero(mask):
            option = env.actions[index]
            if option["type"] == "smooth_qi":
                x, y, w, h = option["region"]
                if any(y <= r < y+h and x <= c < x+w for r,c in active):
                    mask[index] = False
    if impending_trials and decision - last.get("smooth_qi", -5) >= 5:
        qi = np.rint(layer("qi") * env.energy_scale)
        action = _strengthen_trial(env, qi, mask, impending_trials)
        if action:
            return action, "strengthen_breakthrough_trial"
    if "strike_target_harm" in env.layers and decision - last.get("tribulation", -3) >= 3:
        alerts = layer("strike_target_harm")
        repeated = np.where(alerts >= 2/3, alerts, 0)
        if repeated.any():
            action = regional_action(env, mask, "tribulation", repeated)
            if action:
                return action, "stop_repeated_civic_harm"
    hungry = counts("mortal_hungry")
    n_people, n_wolves = pop.get("mortal", 0), pop.get("predator", 0)
    deer = pop.get("herbivore", 0)
    deer_trend = float(layer("grazer_trend")[0, 0])
    forage = layer("plant_food")
    if "soil_moisture" in env.layers and decision - last.get("change_weather", -4) >= 4:
        thirsty = (layer("leaf_potential") > .35) & (forage < .5) & (layer("soil_moisture") < .25) & (layer("qi") > 0)
        target, reason = None, None
        if (layer("scorched").any() and layer("temperature")[0,0] > .08) or layer("temperature")[0,0] > .68:
            target, reason = "rain", "cool_valley"
        elif layer("snowpack")[0,0] > .66 and layer("mortal_hungry").any():
            target, reason = "heat", "thaw_food_supply"
        elif thirsty.sum() >= 3 and not layer("rain").any() and layer("temperature")[0,0] > .08 and layer("root_temperature")[0,0] > .04:
            target, reason = "rain", "rain_for_dry_forage"
        for i in np.flatnonzero(mask) if target else ():
            if env.actions[i]["type"] == "change_weather" and env.actions[i]["target"] == target:
                return int(i), reason
    guarding = bool(layer("blueprint_herbivore")[0, 0])
    protect = 2 < deer <= 28 and deer_trend < -1/7 and n_wolves >= 2
    release = deer >= 64 and deer_trend >= 0
    if ((protect and not guarding) or (release and guarding)) and decision - last.get("herd_profile", -10) >= 8:
        preset = "resilient" if protect else "standard"
        for i in np.flatnonzero(mask):
            a = env.actions[i]
            if a["type"] == "modify_blueprint" and a["kind"] == "herbivore" and a["preset"] == preset:
                return int(i), "protect_declining_herd" if protect else "herd_recovered"
    if deer <= 2 and decision - last.get("herbivore", -10) >= 8 and uses["herbivore"] < 4:
        # Seek a different woodland from the predators, even for identical forage.
        risk = counts("predator")
        shelter = forage + layer("fallen_forage")
        best, index = 0.0, 0
        for i in np.flatnonzero(mask):
            a = env.actions[i]
            if a.get("kind") != "herbivore" or a["type"] != "create_species":
                continue
            x, y, w, h = a["region"]
            danger = risk[max(0,y-5):y+h+5, max(0,x-5):x+w+5].sum()
            score = float(shelter[y:y+h,x:x+w].sum() / (1 + 8 * danger))
            if score > best:
                best, index = score, int(i)
        if index:
            return index, "restore_grazers_in_shelter"
    if n_people and decision - last.get("support_village", -10) >= 3:
        residents = counts("mortal")
        food_need = hungry if food_distress else hungry + residents * (1 - layer("mortal_satiety"))
        action = regional_action(env, mask, "support_village", food_need)
        if action:
            return action, "hungry_residents"
    if n_people and hungry.any() and decision - last.get("move_entity", -10) >= 4:
        refuge = (forage + layer("village_food")) / (1 + counts("predator"))
        action = regional_action(env, mask, "move_entity", refuge, "mortal")
        if action:
            return action, "relocate_resident_to_food"
    if (n_wolves <= 2 and deer >= 40 and deer_trend >= 0
            and decision - last.get("predator", -10) >= 8 and uses["predator"] < 3):
        action = regional_action(env, mask, "create_species", counts("herbivore") + layer("carrion_food"), "predator")
        if action:
            return action, "few_hunters_with_prey"
    if n_people <= 4 and decision - last.get("mortal", -10) >= 8:
        action = regional_action(env, mask, "create_species", forage + layer("village_food"), "mortal")
        if action:
            return action, "few_residents_with_food"
    if decision - last.get("smooth_qi", -10) >= 5:
        # Estimate the local transfer to depleted, productive stands. The
        # normalized qi plane and the public total recover raw local units.
        qi = np.rint(layer("qi") * env.energy_scale)
        recovering = layer("browse_recovery") > 0
        growing = ((layer("tree") > 0) & (forage < .6)
                   & (layer("soil_nutrients") > 0) & ~recovering)
        if field_pressure is not None:
            depleted = np.zeros_like(growing)
            for cell in pressure.get("depleted", ()):
                depleted[tuple(cell)] = True
            growing &= depleted & (qi == 0)
        best, selected = 0, 0
        for i in np.flatnonzero(mask):
            a = env.actions[i]
            if a["type"] != "smooth_qi":
                continue
            x, y, w, h = a["region"]
            cells = np.s_[y:y+h, x:x+w]
            local = qi[cells]
            target = local[growing[cells]]
            if target.size < 3:
                continue
            level = local.mean() * (1 - env.smooth_fee_percent / 100)
            gain = level - target
            score = gain.sum()
            if (gain >= 3).sum() >= 3 and score >= 12 and score > best:
                best, selected = score, int(i)
        if selected:
            return selected, "redistribute_qi_to_depleted_stand"
    return 0, "observe"


class Steward:
    def __init__(self, policy="full", *, last_pack_floor=None):
        self.allowed_powers = POLICIES[policy]
        self.food_distress = policy == "food_distress"
        self.last_pack_floor = 65 if policy == "reserve_pack" and last_pack_floor is None else last_pack_floor
        self.last = {}
        self.uses = Counter()
        self.last_delivery = {}

    def __call__(self, env, obs, info):
        return self.decide(env, obs, info)[0]

    def regional_pair(self, env, obs, info):
        """Choose two independent jobs from the same world observation."""
        first, _ = self.decide(env, obs, info)
        primary = env.actions[first]
        if primary["type"] == "support_village":
            self.last_delivery[tuple(primary["region"])] = env.decisions
        if not first or not primary.get("region") or primary["type"] == "change_weather":
            return first, None
        mask = info["action_mask"].copy()
        for i in np.flatnonzero(mask):
            option = env.actions[i]
            if option["type"] not in ("move_entity", "support_village", "smooth_qi") or option.get("region") == primary["region"]:
                mask[i] = False
        second, _ = self.decide(env, obs, dict(info, action_mask=mask))
        # Village distress and its recovery time belong to that village.
        # Two distant food shortages can legitimately call for the same power.
        if not second and (self.allowed_powers is None or "support_village" in self.allowed_powers):
            for i in np.flatnonzero(mask):
                option = env.actions[i]
                if option["type"] == "support_village":
                    last = self.last_delivery.get(tuple(option["region"]), -10)
                    mask[i] = env.decisions - last >= 3
            second = regional_action(env, mask, "support_village", obs[env.layers.index("mortal_hungry")])
            if second:
                self.uses["support_village"] += 1
                self.last["support_village"] = env.decisions
        if second and env.actions[second]["type"] == "support_village":
            self.last_delivery[tuple(env.actions[second]["region"])] = env.decisions
        return first, second or None

    def decide(self, env, obs, info):
        mask = info["action_mask"]
        reserve_pack = (self.last_pack_floor is not None and self.uses["predator"] == 2
                        and info["population"].get("herbivore", 0) < self.last_pack_floor)
        if self.allowed_powers is not None or reserve_pack:
            mask = mask.copy()
            for i in np.flatnonzero(mask):
                option = env.actions[i]
                kind = option["type"]
                if self.allowed_powers is not None and kind != "none" and kind not in self.allowed_powers:
                    mask[i] = False
                if reserve_pack and kind == "create_species" and option["kind"] == "predator":
                    mask[i] = False
        action, reason = choose(env, obs, info["population"], mask,
                                env.decisions, self.last, self.uses, info.get("impending_trials", ()),
                                food_distress=self.food_distress, field_pressure=info.get("field_pressure", {}))
        selected = env.actions[action]
        key = selected["type"] if selected["type"] == "move_entity" else selected.get("kind", selected["type"])
        if selected["type"] == "modify_blueprint":
            key = "herd_profile"
        self.uses[key] += 1
        if action:
            self.last[key] = env.decisions
        return action, reason
