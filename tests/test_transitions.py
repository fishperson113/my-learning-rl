import json

import numpy as np
import pytest

from god_model.data.transitions import collect


SCENARIO = {"terrain": [[0, 1], [0, 0]], "qi": [[40, 30], [50, 80]]}


def test_transition_alignment_masks_and_seed_split(tmp_path):
    output = tmp_path / "transitions"
    manifest = collect(SCENARIO, output, train_seeds=(2000,), validation_seeds=(3000,))
    assert json.loads((output / "manifest.json").read_bytes()) == manifest
    assert len(manifest["episodes"]) == 6
    assert set(manifest["action_counts"]) >= {"none"}
    for entry in manifest["episodes"]:
        assert (entry["seed"] == 2000) == (entry["split"] == "train")
        with np.load(output / entry["file"], allow_pickle=False) as episode:
            length = len(episode["action"])
            assert episode["observation"].shape[0] == length + 1
            assert episode["action_mask"].shape[0] == length + 1
            assert episode["action_mask"][np.arange(length), episode["action"]].all()
            np.testing.assert_allclose(episode["weighted_reward"].sum(axis=1), episode["reward"], atol=1e-7)
            np.testing.assert_array_equal(episode["total_energy"], np.full(length + 1, 200))
            assert episode["terminated"][-1] or episode["truncated"][-1]
    repeated = collect(SCENARIO, tmp_path / "repeated", train_seeds=(2000,), validation_seeds=(3000,), workers=2)
    assert repeated == manifest
    with pytest.raises(FileExistsError):
        collect(SCENARIO, output, train_seeds=(2000,), validation_seeds=(3000,))


@pytest.mark.parametrize("train, validation", [((2000,), (2000,)), ((1000,), (3000,))])
def test_seed_leakage_is_rejected(tmp_path, train, validation):
    with pytest.raises(ValueError, match="seed"):
        collect(SCENARIO, tmp_path / "invalid", train_seeds=train, validation_seeds=validation)
