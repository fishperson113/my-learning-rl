import json

from scripts.film_formation import record as record_encounter
from scripts.film_grove_recovery import record as record_grove


def frames(path):
    with path.open() as stream:
        next(stream)
        return [json.loads(line) for line in stream]


def test_thunder_interrupts_a_real_shipment_once(tmp_path):
    path = tmp_path / "early.jsonl"
    record_encounter(path, convoy=True, strike_at=0)
    opening, after, *_ = frames(path)
    alarm = next(e for e in after["events"] if e.get("cause") == "thunder")
    carrier = next(a for a in opening["entities"] if a["id"] == alarm["id"])
    drop, = [e for e in after["events"] if e["type"] == "cargo_dropped" and e["id"] == carrier["id"]]
    assert (drop["x"], drop["y"]) == (alarm["from_x"], alarm["from_y"])
    pile = next(p for p in after["resource_piles"] if (p["x"], p["y"]) == (drop["x"], drop["y"]))
    assert pile["items"][carrier["cargo_item"]] == drop["amount"] == carrier["cargo"]
    assert next(a for a in after["entities"] if a["id"] == carrier["id"])["cargo"] == 0


def test_lightning_removes_actual_forage_and_leaves_ash_only_on_hit_trees(tmp_path):
    record_grove(tmp_path, 16)
    wait = frames(tmp_path / "wait.jsonl")
    strike = frames(tmp_path / "strike.jsonl")
    assert wait[:20] == strike[:20]
    events = [e for e in strike[20]["events"] if e["type"] == "canopy_scorched"]
    assert len(events) == 2
    for event in events:
        trees = [next(a for a in r[20]["entities"] if a["id"] == event["id"]) for r in (wait, strike)]
        assert trees[0]["food"] - trees[1]["food"] == event["lost_food"]
        assert 0 < event["ash"] <= event["lost_food"]
        assert trees[1]["state"] == "scorched"
