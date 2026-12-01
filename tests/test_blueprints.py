import numpy as np
import pytest

from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, PredatorRules, TerrainRules, TreeRules
from god_model.env.heaven import HeavenEnv


def modify(kind, preset="resilient", region=(0, 0, 1, 1)):
    return {"type": "modify_blueprint", "kind": kind, "preset": preset, "region": list(region)}


def test_predator_presets_only_change_new_animals():
    core = GridCore([[0] * 4], [[100] * 4], seed=42,
                    rules=TerrainRules(decision_interval=1, blueprints_enabled=True),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules(()),
                    predators=PredatorRules(((3, 0, 20),)))
    first = core.step(modify("predator"))
    assert first["entities"][0]["max_hp"] == 20
    assert first["events"][0]["fee"] == 0
    second = core.step({"type": "create_species", "kind": "predator", "region": [0, 0, 1, 1]})
    assert [e["max_hp"] for e in second["entities"]] == [20, 36, 36, 36]
    assert [e["energy"] for e in second["entities"][1:]] == [5, 5, 5]
    assert core.total_energy == 400
    assert core.version == "1.3.0"


def test_cultivator_preset_is_captured_when_mortal_is_born():
    core = GridCore([[0, 0]], [[200, 200]], seed=42,
                    rules=TerrainRules(decision_interval=1, blueprints_enabled=True),
                    cultivators=CultivatorConfig(initial_mortals=((1, 0, 20),), mortal_ecology=True,
                                                awaken_per_million=1_000_000))
    first = core.step(modify("cultivator"))
    assert first["entities"][0]["realm"] == "qi_refining"
    assert first["entities"][0]["max_hp"] == 20
    second = core.step({"type": "create_species", "kind": "mortal", "region": [0, 0, 1, 1]})
    assert all(e["max_hp"] == 24 for e in second["entities"] if e["id"] != 1)
    third = core.step(modify("cultivator", "standard"))
    assert all(e["max_hp"] == 24 for e in third["entities"] if e["id"] != 1)
    assert core.total_energy == 400


def test_gym_blueprint_masks_and_observation():
    scenario = {"terrain": [[0]], "qi": [[0]], "rules": {"blueprint_fee": 5},
                "trees": {"initial": [], "uptake": 1, "capacity": 10}}
    env = HeavenEnv(scenario)
    obs, info = env.reset(seed=42)
    action_id = env.actions.index(modify("tree"))
    assert info["action_mask"][action_id]
    obs, _, _, _, info = env.step(action_id)
    assert not info["action_mask"][action_id]
    assert info["intervention_energy"] == 0
    assert info["reward_components"]["intervention"] == 0
    assert obs[env.layers.index("blueprint_tree"), 0, 0] == 1
    assert env.environment_spec()["env_version"] == "1.2.0"


@pytest.mark.parametrize(("preset", "creation_cost"), (("resilient", 20), ("standard", 18)))
def test_gym_creation_charges_the_current_preset(preset, creation_cost):
    scenario = {"terrain": [[0]], "qi": [[100]],
                "rules": {"blueprints_enabled": True, "creation_count": 1, "decision_interval": 1},
                "trees": {"initial": [], "uptake": 1, "capacity": 10, "birth_energy": 6}}
    env = HeavenEnv(scenario)
    env.reset(seed=42)
    env.step(env.actions.index(modify("tree")))
    if preset == "standard":
        env.step(env.actions.index(modify("tree", "standard")))
    assert env.core.qi.item() == 100
    creation = {"type": "create_species", "kind": "tree", "region": [0, 0, 1, 1]}
    _, _, _, _, info = env.step(env.actions.index(creation))
    assert info["intervention_energy"] == creation_cost
    assert info["population"]["tree"] == 1
    assert env.core.total_energy == 100


def test_tree_capacity_is_snapshotted_and_reproduction_checks_the_new_cost():
    core = GridCore([[0, 0]], [[100, 100]], seed=42,
                    rules=TerrainRules(decision_interval=1, blueprints_enabled=True, creation_count=1),
                    trees=TreeRules(((0, 0, 3),), 1, 3, birth_threshold=3, birth_energy=2, metabolism=1))
    tick = core.step(modify("tree"))
    assert not any(event["type"] == "birth" for event in tick["events"])
    assert core._trees.capacities[0, 0] == 3
    core.step({"type": "create_species", "kind": "tree", "region": [1, 0, 1, 1]})
    assert core._trees.capacities.tolist() == [[3, 7]]
    core.step(modify("tree", "standard"))
    assert core._trees.capacities.tolist() == [[3, 7]]
    assert core.total_energy == 200


def test_blueprint_change_does_not_move_qi():
    core = GridCore([[0, 0]], [[6, 6]], seed=42, rules=TerrainRules(blueprints_enabled=True),
                    trees=TreeRules((), 1, 10))
    core.step(modify("tree"))
    assert core.blueprints.profiles == {"tree": "resilient"}
    assert core.qi.tolist() == [[6, 6]]


def test_invalid_blueprint_does_not_mutate_world():
    core = GridCore([[0, 0]], [[2, 50]], seed=42, rules=TerrainRules(blueprints_enabled=True),
                    trees=TreeRules((), 1, 10))
    with pytest.raises(ValueError, match="valid preset"):
        core.step(modify("tree", np.array(["resilient"]), (1, 0, 1, 1)))
    assert core.blueprints.profiles == {"tree": "standard"}
    assert core.qi.tolist() == [[2, 50]] and core.tick == 0


def test_spontaneous_herbivore_birth_uses_current_preset_and_cell_qi():
    core = GridCore([[0]], [[50]], seed=42, rules=TerrainRules(blueprints_enabled=True),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules((), qi_birth_threshold=20,
                                    qi_birth_dwell=1, qi_birth_per_million=1_000_000))
    born = core.step(modify("herbivore"))
    assert {e["type"] for e in born["events"]} == {"blueprint_update", "qi_born"}
    assert born["entities"][0]["energy"] == 6
    assert born["entities"][0]["max_hp"] == 12
    assert core.qi.item() == 44 and core.total_energy == 50
