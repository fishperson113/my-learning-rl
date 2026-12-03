import numpy as np
from god_model.core import entity_table

from god_model.core import GridCore, TerrainRules, TreeRules
from god_model.core.herbivores import HerbivoreRules, next_food_step


def test_food_and_qi_are_independent_and_exhaled_qi_returns_to_the_tile():
    def barren_world():
        return GridCore([[0]], [[80]], seed=2, rules=TerrainRules(dwell=100),
                        trees=TreeRules((), 1, 20, food_capacity=4),
                        herbivores=HerbivoreRules(((0, 0, 50),), food_limited=True))

    core = barren_world()
    animal = next(core._herbivores.population.values())
    frame = core.step()
    assert (animal.energy, animal.satiety, animal.combat.hp) == (20, 0, 9)
    assert core.qi.item() == 60 and frame["total_energy"] == 80
    for _ in range(9):
        frame = core.step()
    assert any(e.get("cause") == "starvation" for e in frame["events"])

    core = barren_world()
    animal = next(core._herbivores.population.values())
    core.qi[0, 0] += animal.energy
    animal.energy = 0
    animal.satiety = 40
    for _ in range(19):
        frame = core.step()
    assert animal.mana_empty_ticks == 19 and animal.combat.hp == 10
    frame = core.step()
    assert any(e.get("cause") == "mana_depletion" for e in frame["events"])
    assert frame["total_energy"] == 80


def test_herbivore_walks_around_water_to_nearest_reachable_tree():
    terrain = np.array([[0, 1, 0], [0, 0, 0]])
    tree_energy = np.array([[0, 0, 8], [0, 0, 3]])
    assert next_food_step(terrain, tree_energy, (0, 0)) == (1, 0)
    assert next_food_step(terrain, tree_energy, (1, 1)) == (1, 2)
    assert next_food_step(terrain, tree_energy, (1, 2)) == (1, 2)


def test_herbivore_stays_when_food_is_unreachable():
    assert next_food_step(np.array([[0, 1, 0]]), np.array([[0, 0, 8]]), (0, 0)) == (0, 0)


def test_eating_and_landslide_conserve_energy():
    core = GridCore(
        [[0, 0, 1]], [[80, 80, 80]], seed=42,
        rules=TerrainRules(dwell=100),
        trees=TreeRules(((1, 0, 8),), 1, 20),
        herbivores=HerbivoreRules(((1, 0, 10),), bite=3),
    )
    initial = core.step()
    assert [entity["energy"] for entity in initial["entities"]] == [5, 12]
    assert initial["entities"][1]["hp"] == initial["entities"][1]["max_hp"] == 10
    for _ in range(9):
        core.step()
    record = core.step({"type": "change_terrain", "region": [1, 0, 1, 1], "target": "water"})
    assert not record["entities"]
    assert core.total_energy == 240


def test_adjacent_herbivores_split_birth_energy():
    core = GridCore(
        [[0, 0]], [[40, 40]], seed=42,
        trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules(((0, 0, 18), (1, 0, 18)), adulthood=1,
                                 birth_threshold=16, birth_energy=4),
    )
    tick = core.step()
    assert tick["events"] == [{"type": "birth", "id": 3, "kind": "herbivore", "parent_id": 1}]
    assert [(entity["x"], entity["energy"]) for entity in tick["entities"]] == [(0, 15), (1, 15), (0, 4)]
    assert core.total_energy == 80


def test_herbivore_qi_birth_uses_event_rng_and_cell_reserve():
    core = GridCore(
        [[0]], [[50]], seed=42, trees=TreeRules((), 1, 20),
        herbivores=HerbivoreRules((), qi_birth_threshold=20, qi_birth_dwell=2,
                                 qi_birth_per_million=1_000_000),
    )
    assert not core.step()["entities"]
    record = core.step()
    assert record["events"] == [{"type": "qi_born", "id": 1, "kind": "herbivore", "x": 0, "y": 0}]
    assert core.qi.item() == 46
    assert core.total_energy == 50


def test_entity_column_growth_does_not_add_uninitialized_qi(monkeypatch):
    empty = np.empty

    def dirty_empty(size, *, dtype):
        result = empty(size, dtype=dtype)
        result.fill(42)
        return result

    monkeypatch.setattr(entity_table.np, "empty", dirty_empty)
    core = GridCore([[0]], [[100]], seed=42, trees=TreeRules((), 1, 10),
                    herbivores=HerbivoreRules(((0, 0, 2),) * 17))
    assert core.total_energy == 100
    core.step()
    assert core.total_energy == 100
