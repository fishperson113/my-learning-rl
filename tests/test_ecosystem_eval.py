import json

import pytest

from god_model.env.baselines import idle_policy
from god_model.env.heaven import HeavenEnv
from god_model.env.scenario import build_world
from god_model.eval.ecosystem import placement_policy, replay_episode


def test_replay_records_initial_state_and_every_tick_until_collapse(tmp_path):
    scenario = {"terrain": [[0]], "qi": [[100]], "rules": {"decision_interval": 2}}
    env = HeavenEnv(scenario, max_steps=6, collapse_steps=2)
    path = tmp_path / "episode.jsonl"
    result = replay_episode(env, lambda env, obs, info: int(env.decisions == 0), 42, replay_path=path)

    assert (result["steps"], result["ticks"], result["collapsed"]) == (2, 4, True)
    assert result["invalid_actions"] == 1
    assert result["actions"][0]["applied_action"]["type"] == "none"
    assert not result["actions"][0]["requested_action_valid"]
    assert result["return"] == pytest.approx(sum(result["weighted_reward"].values()))
    assert result["ecology"]["trajectory"]["tick"] == [0, 1, 2, 3, 4]
    assert result["ecology"]["trajectory"]["free_qi"] == [100] * 5
    assert result["ecology"]["presence"]["predator"]["first_absent_tick"] == 0
    assert result["ecology"]["presence"]["predator"]["first_return_tick"] is None

    world = build_world(scenario, seed=42)
    expected = world.json_line(world.header()) + b"".join(world.json_line(world.step()) for _ in range(4))
    assert path.read_bytes() == expected


def test_predator_death_return_and_kills_are_attributed_by_kind():
    scenario = {
        "terrain": [[0]], "qi": [[100]], "rules": {"decision_interval": 1},
        "trees": {"initial": [], "uptake": 1, "capacity": 10},
        "herbivores": {"initial": [[0, 0, 15]], "max_hp": 4},
        "predators": {"initial": [[0, 0, 1]], "birth_energy": 12},
    }
    env = HeavenEnv(scenario, max_steps=3)
    create = env.actions.index({"type": "create_species", "kind": "predator", "region": [0, 0, 1, 1]})

    result = replay_episode(env, lambda env, obs, info: create if env.decisions == 1 else 0, 42)
    ecology = result["ecology"]

    assert ecology["trajectory"]["population"]["predator"] == [1, 0, 3, 3]
    assert ecology["presence"]["predator"] == {
        "present_ticks": 2, "first_present_tick": 0, "first_absent_tick": 1,
        "first_extinction_tick": 1, "first_return_tick": 2,
    }
    assert ecology["deaths_by_kind_and_cause"] == {"predator": {"starvation": 1}, "herbivore": {"hunted": 1}}
    assert ecology["kills_by_attacker_and_victim_kind"] == {"predator": {"herbivore": 1}}
    assert ecology["created_by_kind"] == {"predator": 3}
    assert result["intervention_energy"] == result["budget"]["creation_energy_by_kind"]["predator"] == 48
    assert result["actions"][1]["predator_release_distances"] == [0, 0, 0]
    assert result["budget"]["predator_releases_by_placement"] == {"near": 1}
    assert result["final_population"]["predator"] == 3
    assert sum(phase["end_tick"] - phase["start_tick"] + 1 for phase in ecology["phases"]) == 3


def test_placement_policy_respects_reachable_prey_and_action_mask():
    scenario = {
        "terrain": [[0, 0, 1, 0, 0, 0]], "qi": [[80] * 6], "rules": {"melee_range": 1},
        "trees": {"initial": [], "uptake": 1, "capacity": 10},
        "herbivores": {"initial": [[5, 0, 15]]}, "predators": {"initial": []},
    }
    env = HeavenEnv(scenario)
    obs, info = env.reset(seed=42)
    action = placement_policy(env, obs, info)

    assert info["action_mask"][action]
    assert env.actions[action] == {"type": "create_species", "kind": "predator", "region": [3, 0, 3, 1]}
    info["action_mask"][action] = False
    assert placement_policy(env, obs, info) == 0


def test_far_release_and_terrain_intervention_are_recorded_without_preexisting_predators():
    env = HeavenEnv({
        "terrain": [[0] * 9], "qi": [[100] * 9], "rules": {"decision_interval": 1},
        "trees": {"initial": [], "uptake": 1, "capacity": 10},
        "herbivores": {"initial": [[8, 0, 15]]}, "predators": {"initial": []},
    }, max_steps=2, region_size=4)
    region = [0, 0, 4, 1]
    actions = [env.actions.index(action) for action in (
        {"type": "create_species", "kind": "predator", "region": region},
        {"type": "change_terrain", "target": "water", "region": region},
    )]
    result = replay_episode(env, lambda env, obs, info: actions[env.decisions], 42)

    assert result["actions"][0]["predator_release_distances"] == [8, 7, 6]
    assert result["budget"]["predator_releases_by_placement"] == {"far": 1}
    assert result["ecology"]["terrain_changes_by_cause_and_transition"] == {"heaven": {"grass->water": 4}}
    assert result["ecology"]["deaths_by_kind_and_cause"] == {"predator": {"landslide": 3}}
    assert result["ecology"]["presence"]["predator"] == {
        "present_ticks": 1, "first_present_tick": 1, "first_absent_tick": 0,
        "first_extinction_tick": 2, "first_return_tick": None,
    }


def test_adjacent_blueprint_reversals_and_zero_budget_are_counted():
    env = HeavenEnv({
        "terrain": [[0]], "qi": [[100]],
        "rules": {"decision_interval": 1, "blueprints_enabled": True},
        "trees": {"initial": [], "uptake": 1, "capacity": 10},
    }, max_steps=4)
    region = [0, 0, 1, 1]
    standard, resilient = (env.actions.index({
        "type": "modify_blueprint", "kind": "tree", "preset": preset, "region": region,
    }) for preset in ("standard", "resilient"))
    actions = [resilient, standard, 0, resilient]
    result = replay_episode(env, lambda env, obs, info: actions[env.decisions], 42)

    assert result["budget"]["blueprint_updates_by_kind"] == {"tree": 3}
    assert result["budget"]["blueprint_reversals_by_kind"] == {"tree": 1}
    assert result["budget"]["blueprint_updates_during_absence_by_kind"] == {"tree": 3}
    assert result["budget"]["zero_cost_interventions"] == 3
    assert result["intervention_energy"] == 0
    json.dumps(result)


def test_failed_policy_keeps_existing_replay_and_restores_core_step(tmp_path):
    env = HeavenEnv({"terrain": [[0]], "qi": [[100]]}, max_steps=2)
    path = tmp_path / "stable.jsonl"
    replay_episode(env, idle_policy, 42, replay_path=path)
    original = path.read_bytes()

    def broken_policy(env, obs, info):
        if env.decisions:
            raise AssertionError("broken policy")
        return idle_policy(env, obs, info)

    with pytest.raises(AssertionError, match="broken policy"):
        replay_episode(env, broken_policy, 42, replay_path=path)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
    assert "step" not in vars(env.core)
