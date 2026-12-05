import numpy as np

from god_model.core import GridCore, HerbivoreRules, PredatorRules, TreeRules
from god_model.core.herbivores import Herbivores
from god_model.core.predators import Predators
from god_model.core.utility import UtilityAI


def test_wolves_answer_across_a_detour_and_replay_records_the_source():
    terrain = np.zeros((8, 3), dtype=int)
    terrain[:7, 1] = 1
    qi = np.full_like(terrain, 50)
    ids = iter(range(10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(()), ids)
    rules = PredatorRules(((0, 0, 25), (2, 0, 25)), food_limited=True)
    pack = Predators(qi, terrain, rules, ids)
    for wolf in pack.population.values():
        wolf.age = rules.adulthood
        wolf.satiety = 2 * rules.bite + pack.isolation_ticks
    ai = UtilityAI(3)
    for _ in range(pack.isolation_ticks):
        assert not pack.tick(qi, terrain, (deer, None), None, utility=ai)
    events = pack.tick(qi, terrain, (deer, None), None, utility=ai)
    assert events == [
        {"type": "follow_howl", "id": 0, "x": 0, "y": 1, "sound_x": 2, "sound_y": 0},
        {"type": "follow_howl", "id": 1, "x": 2, "y": 1, "sound_x": 0, "sound_y": 0},
    ]


def test_isolated_mates_follow_only_a_reachable_call_after_waiting():
    terrain = np.zeros((1, 17), dtype=int)
    rules = PredatorRules(((0, 0, 25), (16, 0, 25)), food_limited=True)
    pack = Predators(np.full_like(terrain, 40), terrain, rules, iter(range(2)).__next__)
    for wolf in pack.population.values():
        wolf.age = rules.adulthood
        wolf.satiety = 2 * rules.bite
    pack.adult_positions = [(0, 0), (0, 16)]
    pack._update_mate_calls()
    assert not pack.mate_calls
    for wolf in pack.population.values():
        wolf.age += pack.isolation_ticks
    pack._update_mate_calls()
    assert next(pack._follow_howl(0, (0, 0))).step == (0, 1)
    terrain[0, 8] = 1
    assert not list(pack._follow_howl(0, (0, 0)))
    pack.population[1].satiety = 0
    pack._update_mate_calls()
    assert not list(pack._follow_howl(0, (0, 0)))
    pack.population[1].x = 1
    pack.adult_positions = [(0, 0), (0, 1)]
    pack._update_mate_calls()
    assert not pack.isolated_since


def test_predator_and_herbivore_exchange_damage_and_conserve_qi():
    core = GridCore(
        [[0]], [[300]], seed=42,
        trees=TreeRules((), 1, 10),
        herbivores=HerbivoreRules(((0, 0, 20),), max_hp=4),
        predators=PredatorRules(((0, 0, 30),)),
    )
    tick = core.step()
    assert any(event["type"] == "attack" for event in tick["events"])
    assert any(event["type"] == "kill" for event in tick["events"])
    assert [entity["kind"] for entity in tick["entities"]] == ["predator"]
    assert tick["entities"][0]["hp"] < tick["entities"][0]["max_hp"]
    assert core.total_energy == 300


def test_herbivore_flees_when_there_is_a_dry_escape_route():
    core = GridCore(
        [[0, 0]], [[100, 100]], seed=42, trees=TreeRules((), 1, 10),
        herbivores=HerbivoreRules(((0, 0, 20),)),
        predators=PredatorRules(((0, 0, 30),)),
    )
    tick = core.step()
    herbivore = next(entity for entity in tick["entities"] if entity["kind"] == "herbivore")
    assert (herbivore["x"], herbivore["state"]) == (1, "flee")
    assert core.total_energy == 200
