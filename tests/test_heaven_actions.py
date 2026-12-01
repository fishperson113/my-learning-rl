import pytest

from god_model.core import GridCore, TerrainRules


def test_smoothing_spreads_fee_and_preserves_integer_energy():
    core = GridCore(
        [[0, 0, 0, 0]], [[0, 20, 0, 0]], seed=42,
        rules=TerrainRules(smooth_fee_percent=20),
    )
    record = core.step({"type": "smooth_qi", "region": [1, 0, 2, 1]})
    assert record["events"] == [{"type": "smooth_qi", "region": [1, 0, 2, 1]}]
    assert core.qi.tolist() == [[2, 8, 8, 2]]
    assert core.total_energy == 20


def test_smoothing_rejects_an_empty_region_before_mutation():
    core = GridCore([[0, 0]], [[0, 20]], seed=42)
    with pytest.raises(ValueError):
        core.step({"type": "smooth_qi", "region": [0, 0, 1, 1]})
    assert core.qi.tolist() == [[0, 20]]
    assert core.tick == 0
