"""Hand-authored Heaven decisions used as the reference policy for the valley."""
from collections import Counter

import numpy as np


POLICIES = {
    "full": None,
    "reserve_pack": None,
    "population": {"create_species", "modify_blueprint"},
    "resources": {"support_village", "smooth_qi"},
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


def choose(env, obs, pop, mask, decision, last, uses):
    def layer(name):
        return obs[env.layers.index(name)]

    def counts(name):
        density = layer(name)
        return density / np.maximum(1 - density, 1e-6)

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
        food_need = hungry + residents * (1 - layer("mortal_satiety"))
        action = regional_action(env, mask, "support_village", food_need)
        if action:
            return action, "hungry_residents"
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
        self.last_pack_floor = 65 if policy == "reserve_pack" and last_pack_floor is None else last_pack_floor
        self.last = {}
        self.uses = Counter()

    def __call__(self, env, obs, info):
        return self.decide(env, obs, info)[0]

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
                                env.decisions, self.last, self.uses)
        selected = env.actions[action]
        key = selected.get("kind", selected["type"])
        if selected["type"] == "modify_blueprint":
            key = "herd_profile"
        self.uses[key] += 1
        if action:
            self.last[key] = env.decisions
        return action, reason
