import pytest

from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, PredatorRules, TerrainRules, TreeRules
from god_model.core.cultivation import Realm


def test_hungry_herbivore_picks_richer_reachable_food():
    world = GridCore(
        [[0, 0, 0]], [[100, 100, 100]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules(((0, 0, 2), (2, 0, 30)), 1, 40),
        herbivores=HerbivoreRules(((0, 0, 6),), bite=6),
    )

    record = world.step()

    herbivore = next(entity for entity in record["entities"] if entity["kind"] == "herbivore")
    assert (herbivore["x"], herbivore["state"]) == (1, "move")
    assert world.total_energy == 300


def test_herbivore_escapes_an_adjacent_predator_before_stopping_to_eat():
    world = GridCore(
        [[0, 0, 0]], [[100, 100, 100]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True, melee_range=1),
        trees=TreeRules(((1, 0, 15),), 1, 30),
        herbivores=HerbivoreRules(((1, 0, 8),), attack=20),
        predators=PredatorRules(((0, 0, 20),)),
    )

    record = world.step()

    herbivore = next(entity for entity in record["entities"] if entity["kind"] == "herbivore")
    assert (herbivore["x"], herbivore["state"]) == (2, "flee")
    assert all(event["type"] != "attack" for event in record["events"])


def test_predator_passes_up_lethal_retaliation_to_approach_vulnerable_prey():
    world = GridCore(
        [[0, 0, 0]], [[100, 100, 100]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 10), (2, 0, 24)), max_hp=6),
        predators=PredatorRules(((0, 0, 10),)),
    )
    world._herbivores.population[1].combat.attack = 30

    record = world.step()

    predator = next(entity for entity in record["entities"] if entity["kind"] == "predator")
    assert (predator["x"], predator["state"]) == (1, "move")
    assert all(event["type"] != "attack" for event in record["events"])
    assert world.total_energy == 300


def test_predator_saves_mana_when_a_basic_attack_already_kills():
    world = GridCore(
        [[0]], [[100]], seed=42, rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 12),), max_hp=4),
        predators=PredatorRules(((0, 0, 3),)),
    )

    record = world.step()

    predator, = record["entities"]
    assert (predator["kind"], predator["energy"], predator["hp"]) == ("predator", 6, 17)
    assert world.total_energy == 100


def test_predator_saves_mana_when_a_boost_would_starve_it_before_the_next_strike():
    world = GridCore(
        [[0]], [[100]], seed=0, rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 40),), max_hp=12),
        predators=PredatorRules(((0, 0, 4),)),
    )

    record = world.step()

    herbivore, predator = record["entities"]
    assert herbivore["hp"] == 7
    assert predator["energy"] == 3
    assert world.total_energy == 100


def test_predator_approaches_richer_prey_when_the_nearest_carries_little_qi():
    world = GridCore(
        [[0, 0, 0]], [[100, 100, 100]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 4), (2, 0, 58)), max_hp=4),
        predators=PredatorRules(((0, 0, 10),)),
    )

    record = world.step()

    predator = next(entity for entity in record["entities"] if entity["kind"] == "predator")
    assert (predator["x"], predator["state"]) == (1, "move")
    assert all(event["type"] != "attack" for event in record["events"])


@pytest.mark.parametrize(("seed", "attacks"), [(0, True), (2, False)])
def test_predator_personality_changes_appetite_for_a_costly_fight(seed, attacks):
    world = GridCore(
        [[0]], [[100]], seed=seed, rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 8),), max_hp=4, attack=7),
        predators=PredatorRules(((0, 0, 20),), max_hp=10),
    )

    record = world.step()

    assert any(event["type"] == "attack" for event in record["events"]) is attacks


def test_predator_can_hunt_a_vulnerable_cultivator():
    world = GridCore(
        [[0]], [[100]], seed=42, rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules((), 1, 20), herbivores=HerbivoreRules(()),
        predators=PredatorRules(((0, 0, 10),)),
        cultivators=CultivatorConfig(initial_mortals=((0, 0, 30),)),
    )
    target_id, person = next(world._cultivators.people.items())
    world._cultivators._promote(person, Realm.QI_REFINING)
    person.combat.hp = 6

    record = world.step()

    assert [entity["kind"] for entity in record["entities"]] == ["predator"]
    assert any(event["type"] == "kill" and event["target_id"] == target_id for event in record["events"])
    assert world.total_energy == 100


def test_predator_retreats_from_an_adjacent_cultivator_that_can_kill_it():
    world = GridCore(
        [[0, 0, 0]], [[100, 100, 100]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True, melee_range=1),
        trees=TreeRules((), 1, 20), herbivores=HerbivoreRules(()),
        predators=PredatorRules(((1, 0, 10),), max_hp=10),
        cultivators=CultivatorConfig(initial_mortals=((0, 0, 35),)),
    )
    _, person = next(world._cultivators.people.items())
    world._cultivators._promote(person, Realm.GOLDEN_CORE)

    record = world.step()

    predator = next(entity for entity in record["entities"] if entity["kind"] == "predator")
    assert (predator["x"], predator["state"]) == (2, "flee")
    assert world.total_energy == 300
