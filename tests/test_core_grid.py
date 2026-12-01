import hashlib

import numpy as np
import pytest

from god_model.core import GridCore, TerrainRules


def test_diffusion_uses_capacity_and_start_of_tick():
    world = GridCore([[0, 1, 0]], [[64, 32, 0]], seed=42)
    world.step()
    assert world.qi.dtype == np.int64
    assert world.qi.tolist() == [[58, 36, 2]]
    assert world.total_energy == 96


def test_terrain_updates_and_conserves_energy():
    rules = TerrainRules(water_high=0, water_low=0, dwell=2, intervention_fee=5)
    world = GridCore([[0, 1, 0]], [[80, 80, 80]], seed=42, rules=rules)
    assert not world.step()["terrain_changes"]
    assert len(world.step()["terrain_changes"]) == 2
    assert world.terrain.tolist() == [[1, 1, 1]]
    assert world.total_energy == 240
    world = GridCore([[0, 1, 0]], [[80, 80, 80]], seed=42, rules=rules)
    record = world.step({"type": "change_terrain", "region": [0, 0, 1, 1], "target": "mountain"})
    assert record["terrain_changes"] == [
        {"x": 0, "y": 0, "from": 0, "to": 2, "cause": "heaven"}
    ]
    assert world.total_energy == 240


def test_replay_and_int64_limits():
    def run():
        world = GridCore([[0, 1], [2, 3]], [[500, 0], [4, 2]], seed=42)
        digest = hashlib.sha256(world.json_line(world.header()))
        for _ in range(100):
            digest.update(world.json_line(world.step()))
            assert world.total_energy == 506
        return digest.hexdigest()

    assert run() == run()
    with pytest.raises(ValueError):
        GridCore([[0, 0]], [[2**63 - 1, 1]], seed=0)


def test_header_keeps_the_effective_capacities_after_input_list_changes():
    capacities = [1, 2, 3, 4]
    world = GridCore([[0, 2]], [[0, 96]], seed=2, rules=TerrainRules(capacities=capacities))
    capacities[2] = 5
    assert world.header()["terrain_rules"]["capacities"] == (1, 2, 3, 4)
    world.step()
    assert world.qi.tolist() == [[4, 92]]
