import json
from pathlib import Path

from god_model.env.scenario import build_world


def test_frozen_scenario_builds_independent_worlds():
    reference = Path(__file__).resolve().parents[1] / "configs" / "core-reference.json"
    case = json.loads(reference.read_text(encoding="utf-8"))["health_case"]
    first = build_world(case["config"], seed=case["seed"])
    second = build_world(case["config"], seed=case["seed"])
    header = second.header()
    assert first.header() == header
    initial_energy = second.total_energy
    for _ in range(5):
        first.step()
    assert second.tick == 0
    assert second.header() == header
    assert first.total_energy == second.total_energy == initial_energy
