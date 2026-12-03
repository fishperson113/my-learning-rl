import pytest

from god_model.core import GridCore, TerrainRules, TreeRules


def test_tree_growth_and_flood_return():
    core = GridCore(
        [[0, 1]], [[30, 30]], seed=42,
        trees=TreeRules(initial=((0, 0, 8),), uptake=2, capacity=20),
        rules=TerrainRules(dwell=100, intervention_fee=1),
    )
    tick = core.step()
    assert tick["entities"][0]["energy"] == 9
    assert core.total_energy == 60
    for _ in range(9):
        core.step()
    tick = core.step({"type": "change_terrain", "region": [0, 0, 1, 1], "target": "water"})
    assert tick["entities"] == []
    assert tick["events"] == [{"type": "tree_fall", "id": 1, "kind": "tree", "cause": "flood"}]
    assert int(core.qi.sum()) == core.total_energy == 60


def test_tree_lost_to_natural_flood_in_same_tick():
    core = GridCore(
        [[0, 1]], [[30, 30]], seed=0,
        trees=TreeRules(initial=((0, 0, 8),), uptake=2, capacity=20),
        rules=TerrainRules(water_high=0, water_low=0, dwell=1),
    )
    tick = core.step()
    assert tick["terrain_changes"][0]["cause"] == "natural"
    assert not tick["entities"]
    assert core.total_energy == 60


def test_tree_initial_energy_cannot_exceed_cell_qi():
    with pytest.raises(ValueError):
        GridCore([[0]], [[1]], seed=0, trees=TreeRules(initial=((0, 0, 8),), uptake=2, capacity=20))


def test_healthy_tree_with_no_age_limit_survives_past_140():
    core = GridCore([[0]], [[30]], seed=42,
                    trees=TreeRules(initial=((0, 0, 8),), uptake=2, capacity=20, lifespan=None))
    for _ in range(160):
        tick = core.step()
        assert tick["entities"][0]["id"] == 1
        assert core.total_energy == 30


def test_tree_lifecycle_birth_and_old_age():
    core = GridCore(
        [[0, 0]], [[30, 30]], seed=42,
        trees=TreeRules(initial=((0, 0, 8),), uptake=2, capacity=20,
                        metabolism=1, lifespan=2, birth_threshold=9,
                        birth_energy=4, cooldown=1),
    )
    first = core.step()
    assert first["events"] == [{"type": "birth", "id": 2, "kind": "tree", "parent_id": 1}]
    assert [tree["energy"] for tree in first["entities"]] == [5, 4]
    second = core.step()
    assert {"type": "death", "id": 1, "cause": "old_age"} in second["events"]
    assert core.total_energy == 60


def test_qi_birth_uses_dwell_and_cell_energy():
    core = GridCore(
        [[0]], [[30]], seed=42,
        trees=TreeRules(initial=(), uptake=2, capacity=20, birth_energy=4,
                        qi_birth_threshold=20, qi_birth_dwell=2, qi_birth_per_million=1_000_000),
    )
    assert not core.step()["entities"]
    second = core.step()
    assert second["events"] == [{"type": "qi_born", "id": 1, "kind": "tree", "x": 0, "y": 0}]
    assert core.qi.item() == 26
    assert core.total_energy == 30
