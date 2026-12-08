"""Seeded personality, local movement and per-entity utility scoring."""

from dataclasses import dataclass
from hashlib import blake2b

from .navigation import nearby_paths as nearby_paths  # Public import retained for existing callers.
from .navigation import walk


@dataclass(frozen=True)
class Personality:
    name: str
    boldness: float
    ambition: float


PERSONALITIES = (
    Personality("cautious", 0.20, 0.35),
    Personality("bold", 0.80, 0.45),
    Personality("ambitious", 0.50, 0.85),
)


@dataclass(frozen=True)
class Choice:
    action: str
    score: float
    step: tuple[int, int] | None = None
    target_id: int | None = None
    use_mana: bool = True
    sound_cell: tuple[int, int] | None = None
    destination: tuple[int, int] | None = None


class UtilityAI:
    weather = None
    relief = None
    guidance_bonus = 0.20
    commitment_bonus = 0.04

    def __init__(self, seed):
        self.seed = seed
        self.progress = {}
        self.debug_entity_id = None
        self.trace = None
        self._guides = {}
        self._previous_targets = {}

    def traits(self, entity_id):
        value = blake2b(f"{self.seed}:{entity_id}".encode(), digest_size=2).digest()
        return PERSONALITIES[int.from_bytes(value, "little") % len(PERSONALITIES)]

    def guide(self, entity_id, target, *, expires_at):
        self._guides[entity_id] = (target, expires_at)

    def begin_tick(self, tick):
        self.trace = None
        self._guides = {key: guide for key, guide in self._guides.items() if guide[1] > tick}

    def finish_tick(self, live_ids):
        for state in (self._guides, self._previous_targets, self.progress):
            for key in state.keys() - live_ids:
                del state[key]

    def guidance(self):
        return [{"entity_id": key, "target": [x, y], "expires_at": expires_at}
                for key, ((y, x), expires_at) in sorted(self._guides.items())]

    def refuge(self, paths, sheltered, satiety, risks=None):
        sky = self.weather
        if not sky or satiety < .35:
            return []
        exposure = max(.48 if sky.daylight < .24 else 0, .6 if sky.kind in ("rain", "wind") else 0,
                       .85 if sky.kind in ("storm", "snow") or sky.temperature >= 32 or sky.temperature < 0 else 0)
        if not exposure:
            return []
        best = None
        for spot, (distance, first) in paths.items():
            if sheltered(spot):
                risk = max(risks[spot], risks[first]) if risks else 0
                score = exposure * satiety - .055 * distance - 1.6 * risk
                if best is None or score > best.score:
                    best = Choice("shelter", score, first if distance else None, destination=spot)
        return [best] if best else []

    def choose(self, entity_id, terrain, pos, choices, actor=None):
        options = list(choices)
        if self.weather and actor in ("mortal","herbivore","predator"):
            retreat = self.weather.shore_step(pos,self.relief)
            if retreat is not None:
                options.append(Choice("leave_ice", 5., retreat))
        guide = self._guides.get(entity_id)
        guide_step = None
        if guide is not None and pos != guide[0]:
            guide_step = next((first for cell, _, first in walk(terrain, pos, None, self.relief) if cell == guide[0]), None)
            if guide_step is not None and not any(option.step == guide_step and option.action != "flee"
                                                  for option in options):
                options.append(Choice("follow_guidance", 0.25, guide_step, destination=guide[0]))

        current_target = self._previous_targets.get(entity_id)
        inspect = entity_id == self.debug_entity_id
        candidates = [] if inspect else None
        best, best_score, best_detail = None, float("-inf"), None
        for option in options:
            if self.relief and option.step is not None and self.relief.raycast(pos, option.step) is not None:
                continue
            guided = guide_step is not None and option.step == guide_step and option.action != "flee"
            bonus = self.guidance_bonus if guided else 0.0
            commitment = self.commitment_bonus if current_target is not None and option.target_id == current_target else 0.0
            climate = 0.
            if self.weather and actor:
                sky = self.weather
                dusk = 1 - sky.daylight
                if actor == "predator" and option.action in ("hunt", "investigate_sound", "search_ground"):
                    climate = .17*dusk - (.21 if sky.kind in ("storm", "fog") and option.step else 0)
                elif actor == "herbivore" and option.action in ("eat", "scavenge"):
                    climate = .12*sky.daylight + (.10 if sky.season == "winter" else 0)
                elif actor == "mortal" and option.action in ("resource_job", "harvest_food", "supply_village"):
                    climate = .12*sky.daylight - .25*dusk - (.24 if sky.kind in ("storm","snow","heat") else 0)
                elif actor == "cultivator" and option.action == "cultivate":
                    climate = .22*dusk + (.12 if sky.kind == "fog" else 0)
            score = option.score + bonus + commitment + climate
            if inspect:
                detail = {"action": option.action, "target_id": option.target_id,
                          "step": None if option.step is None else [option.step[1], option.step[0]],
                          "base": option.score, "guidance_bonus": bonus,
                          "commitment_bonus": commitment, "total": score}
                if self.weather and actor:
                    detail["climate"] = climate
                if option.target_id is not None and option.step is None and option.action in ("hunt", "fight"):
                    detail["use_mana"] = option.use_mana
                candidates.append(detail)
            if score > best_score:
                best, best_score = option, score
                if inspect:
                    best_detail = detail

        if best is None:
            best = Choice("idle", 0.0)
        if best.target_id is not None:
            self._previous_targets[entity_id] = best.target_id
        else:
            self._previous_targets.pop(entity_id, None)
        if inspect:
            self.trace = {"entity_id": entity_id, "personality": self.traits(entity_id).name,
                          "chosen": best_detail, "candidates": candidates}
        return best
