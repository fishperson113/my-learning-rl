import pytest

from god_model.core import GridCore, TerrainRules, TreeRules


def test_creates_species_with_regional_energy_and_global_fee():
    core = GridCore([[0, 0, 0]], [[100, 100, 100]], seed=1,
                    trees=TreeRules((), 1, 20, birth_energy=4), rules=TerrainRules(decision_interval=1))
    action = {"type": "create_species", "kind": "tree", "region": [0, 0, 3, 1]}
    result = core.step(action)
    assert result["events"][0] == {"type": "heaven_create", "kind": "tree", "ids": [1, 2, 3],
                                    "region": [0, 0, 3, 1]}
    assert len(result["entities"]) == 3
    assert core.total_energy == 300
    with pytest.raises(ValueError):
        core.step(action)
    assert core.tick == 1
