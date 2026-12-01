from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from god_model.env.heaven import HeavenEnv
from god_model.planning import PlanningSettings, ShootPlanner
from god_model.planning.evaluation import evaluate_planning, matching_environment


OBSERVATION = np.zeros((1, 1, 1), dtype=np.float32)
MASK = np.array([True, True, True, False])


class FakeWorldModel:
    def __init__(self):
        self.actions = []

    def encode(self, observation):
        assert observation.shape == (1, 1, 1, 1)
        return observation

    def predict(self, latent, action):
        assert not torch.is_grad_enabled()
        self.actions.append(action.tolist())
        return torch.where(action[:, None, None, None] > 0, action[:, None, None, None], latent)

    def reward(self, latent, action, after):
        assert latent.shape == after.shape
        assert action.dtype == torch.long
        initial = latent.flatten() == 0
        first_rewards = latent.new_tensor([0.0, 1.0, 0.4, 100.0])
        idle_rewards = 2.0 * (latent.flatten() == 2)
        return torch.where(initial, first_rewards[action], idle_rewards)


def prior(observation, mask):
    assert observation is OBSERVATION
    assert mask.tolist() == MASK.tolist()
    return np.array([0.01, 0.55, 0.20, 0.90])


def test_planner_compares_batched_legal_first_actions_with_idle_continuation():
    world = FakeWorldModel()
    planner = ShootPlanner(world, prior, PlanningSettings(horizon=2, candidates=2))

    assert planner(OBSERVATION, MASK) == 2
    assert world.actions == [[1, 2, 0], [0, 0, 0]]


def test_planner_can_limit_search_to_remaining_decisions():
    world = FakeWorldModel()
    planner = ShootPlanner(world, prior, PlanningSettings(horizon=3, candidates=2))

    assert planner(OBSERVATION, MASK, remaining_decisions=1) == 1
    assert world.actions == [[1, 2, 0]]


def test_planner_returns_ppo_preference_if_every_forecast_is_non_finite():
    class NonFiniteWorld(FakeWorldModel):
        def reward(self, latent, action, after):
            return latent.new_full(action.shape, float("nan"))

    planner = ShootPlanner(NonFiniteWorld(), prior)

    assert planner(OBSERVATION, MASK) == 1


def test_planner_keeps_ppo_preference_when_scores_tie():
    class FlatWorld(FakeWorldModel):
        def reward(self, latent, action, after):
            return latent.new_zeros(action.shape)

    planner = ShootPlanner(FlatWorld(), prior)

    assert planner(OBSERVATION, MASK) == 1


def test_planner_rejects_mask_without_universally_legal_idle():
    planner = ShootPlanner(FakeWorldModel(), prior)

    with pytest.raises(ValueError, match="Idle"):
        planner(OBSERVATION, np.array([False, True, True, False]))


def test_equivalent_blueprint_regions_cannot_fill_the_search_budget():
    class BlueprintWorld(FakeWorldModel):
        env_spec = {"actions": [
            {"type": "none", "region": None},
            *({"type": "modify_blueprint", "kind": "predator", "preset": "resilient",
               "region": [x, 0, 1, 1]} for x in range(9)),
            {"type": "smooth_qi", "region": [0, 0, 1, 1]},
            {"type": "smooth_qi", "region": [1, 0, 1, 1]},
            {"type": "modify_blueprint", "kind": "predator", "preset": "standard", "region": [0, 0, 1, 1]},
            {"type": "modify_blueprint", "kind": "herbivore", "preset": "resilient", "region": [0, 0, 1, 1]},
        ]}

        def reward(self, latent, action, after):
            return (action == 11).float()

    world = BlueprintWorld()
    mask = np.ones(14, dtype=bool)
    mask[9] = False

    def ranked_prior(observation, real_mask):
        np.testing.assert_array_equal(real_mask, mask)
        return np.array([0.01, *np.linspace(0.6, 0.95, 9), 0.5, 0.4, 0.3, 0.2])

    planner = ShootPlanner(world, ranked_prior, PlanningSettings(horizon=1, candidates=8))

    assert planner(OBSERVATION, mask) == 11
    assert world.actions == [[8, 10, 11, 12, 13, 0]]


def test_blueprint_region_aliases_have_the_same_real_transition_and_cost():
    env = HeavenEnv({
        "terrain": [[0, 0]],
        "qi": [[30, 80]],
        "rules": {"blueprints_enabled": True, "decision_interval": 1},
        "trees": {"initial": [[0, 0, 10]], "uptake": 1, "capacity": 24},
    }, region_size=1)
    results = []
    for x in (0, 1):
        action_id = env.actions.index({
            "type": "modify_blueprint", "kind": "tree", "preset": "resilient", "region": [x, 0, 1, 1],
        })
        _, info = env.reset(seed=1000)
        assert info["action_mask"][action_id]
        results.append(env.step(action_id))

    left, right = results
    np.testing.assert_array_equal(left[0], right[0])
    assert left[1:4] == right[1:4]
    assert left[4]["intervention_energy"] == right[4]["intervention_energy"] == 0
    np.testing.assert_array_equal(left[4]["action_mask"], right[4]["action_mask"])
    assert left[4]["applied_action"]["region"] != right[4]["applied_action"]["region"]


def test_evaluation_restores_environment_from_matching_model_metadata():
    scenario = {"terrain": [[0, 0, 0, 0]], "qi": [[10, 10, 10, 10]]}
    spec = HeavenEnv(scenario, region_size=2, max_steps=20, collapse_steps=3).environment_spec()
    ppo = SimpleNamespace(training_spec={"environment": spec})
    jepa = SimpleNamespace(env_spec=spec)

    assert matching_environment(ppo, jepa).environment_spec() == spec


def test_evaluation_rejects_checkpoint_mismatch_before_running_episodes():
    scenario = {"terrain": [[0]], "qi": [[10]]}
    spec = HeavenEnv(scenario).environment_spec()
    ppo = SimpleNamespace(training_spec={"environment": spec})
    jepa = SimpleNamespace(env_spec=spec | {"max_steps": 20})

    with pytest.raises(ValueError, match="PPO and JEPA"):
        matching_environment(ppo, jepa)


@pytest.mark.parametrize("horizons", [(3,), (1, 3)])
def test_paired_evaluation_reuses_seed_and_measures_actual_intervention_spend(horizons):
    scenario = {"terrain": [[0, 0]], "qi": [[10, 10]]}
    spec = HeavenEnv(scenario, max_steps=2).environment_spec()

    class PriorPolicy:
        def set_training_mode(self, mode):
            assert mode is False

        def obs_to_tensor(self, obs):
            return torch.from_numpy(obs), False

        def get_distribution(self, observation, action_masks):
            probs = torch.from_numpy(action_masks.astype(np.float32))[None]
            return SimpleNamespace(distribution=SimpleNamespace(probs=probs))

    class EvaluationPPO:
        num_timesteps = 4
        training_spec = {"environment": spec, "seed": 42}
        policy = PriorPolicy()
        calls = 0

        def predict(self, observation, action_masks, deterministic):
            assert deterministic and action_masks[0]
            self.calls += 1
            return np.array(0), None

    class EvaluationWorld:
        env_spec = spec
        data_seeds = {"train": [2000], "validation": [3000]}

        def encode(self, observation):
            return observation

        def predict(self, latent, action):
            return latent

        def reward(self, latent, action, after):
            return (action != 0).float()

    ppo = EvaluationPPO()
    report = evaluate_planning(ppo, EvaluationWorld(), seeds=(1000,), horizons=horizons)
    pair, = report["episodes"]

    assert pair["seed"] == pair["ppo"]["seed"] == 1000
    assert pair["ppo"]["intervention_energy"] == 0
    assert ppo.calls == 2
    for name in ("planning",) if len(horizons) == 1 else ("planning_h1", "planning_h3"):
        assert pair[name]["seed"] == 1000
        assert pair[name]["intervention_energy"] > 0
        assert pair[name]["invalid_actions"] == 0
        assert pair[f"{name}_minus_ppo"]["predator_ticks"] == 0
    summary = report["summary"] if len(horizons) == 1 else report["summary"]["planning_h3"]
    assert summary["mean_planning_minus_ppo"]["intervention_energy"] > 0
