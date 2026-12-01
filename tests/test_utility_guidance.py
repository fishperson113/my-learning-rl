import numpy as np
import pytest

from god_model.core import GridCore, HerbivoreRules, TerrainRules, TreeRules


def make_world():
    return GridCore([[0] * 4, [0] * 4], [[100] * 4, [100] * 4], seed=42,
                    rules=TerrainRules(decision_interval=2, utility_ai_enabled=True),
                    trees=TreeRules((), 1, 10),
                    herbivores=HerbivoreRules(((0, 0, 20), (0, 1, 20))))


def test_core_guidance_targets_one_entity_and_expires():
    guided, baseline = make_world(), make_world()
    guided.trace_utility(1)
    action = {"type": "guide_entity", "entity_id": 1, "target": [3, 0]}
    first = guided.step(action)
    unchanged = baseline.step()
    assert first["action"] == action
    assert first["guidance"] == [{"entity_id": 1, "target": [3, 0], "expires_at": 2}]
    assert first["entities"][0]["x"] == 1
    assert first["entities"][1] == unchanged["entities"][1]
    assert first["total_energy"] == unchanged["total_energy"] == 800
    trace = first["utility_debug"]
    assert trace["entity_id"] == 1
    assert trace["chosen"]["guidance_bonus"] == 0.2
    assert trace["chosen"]["total"] > trace["chosen"]["base"]
    assert guided.step()["guidance"]
    assert guided.step()["guidance"] == []


def test_guidance_can_be_overruled_by_a_higher_utility():
    from god_model.core.utility import Choice, UtilityAI

    core = make_world()
    utility = UtilityAI(42)
    utility.guide(1, (0, 3), expires_at=2)
    utility.debug_entity_id = 1
    options = [Choice("flee", 0.85, (1, 0)), Choice("seek_qi", 0.50, (0, 1))]
    assert utility.choose(1, core.terrain, (0, 0), options).action == "flee"
    assert utility.trace["candidates"][1]["guidance_bonus"] == 0.2
    assert utility.choose(2, core.terrain, (0, 0), options).action == "flee"


def test_guidance_prefers_a_legal_step_around_water():
    from god_model.core.utility import Choice, UtilityAI

    utility = UtilityAI(42)
    terrain = np.array([[0, 1, 0], [0, 0, 0]])
    utility.guide(1, (0, 2), expires_at=2)
    choice = utility.choose(1, terrain, (0, 0), [Choice("idle", 0.1)])
    assert choice.step == (1, 0)


def test_personality_is_seeded_and_stable_for_each_entity():
    from god_model.core.utility import UtilityAI

    first, second = UtilityAI(42), UtilityAI(42)
    people = [first.traits(entity_id) for entity_id in range(1, 20)]
    assert people == [second.traits(entity_id) for entity_id in range(1, 20)]
    assert len({traits.name for traits in people}) == 3


def test_utility_debug_leaves_simulation_unchanged():
    inspect, baseline = make_world(), make_world()
    inspect.trace_utility(1)
    for _ in range(4):
        record = inspect.step()
        assert record.pop("utility_debug")["entity_id"] == 1
        assert record == baseline.step()
    assert inspect.version == "1.4.0"
    assert "guide_entity" in inspect.header()["env_spec"]["actions"]


def test_invalid_guidance_does_not_advance_world():
    core = make_world()
    with pytest.raises(ValueError, match="living mobile entity"):
        core.step({"type": "guide_entity", "entity_id": 999, "target": [3, 0]})
    with pytest.raises(ValueError, match="dry cell"):
        core.step({"type": "guide_entity", "entity_id": 1, "target": [4, 0]})
    assert core.tick == 0
    assert core.total_energy == 800
