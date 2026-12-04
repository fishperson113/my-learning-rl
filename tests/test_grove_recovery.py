import json

from scripts.film_grove_recovery import record


def test_depleted_grove_sheds_recovers_or_dies(tmp_path):
    record(tmp_path, 16)
    logs = {}
    for policy in ("wait", "smooth"):
        with (tmp_path / f"{policy}.jsonl").open() as stream:
            next(stream)
            logs[policy] = [json.loads(line) for line in stream]
    assert logs["wait"][:20] == logs["smooth"][:20]
    ids = {
        a["id"]
        for a in logs["wait"][0]["entities"]
        if a["kind"] == "tree" and 5 <= a["x"] <= 10 and 4 <= a["y"] <= 8
    }
    assert len(ids) == 8
    for frames in logs.values():
        drought_states = {
            a["state"] for f in frames[:20] for a in f["entities"] if a["id"] in ids
        }
        assert {"wilting", "withered"} <= drought_states
    deaths = {
        e["id"]
        for f in logs["wait"]
        for e in f["events"]
        if e.get("cause") == "qi_drought"
    }
    assert ids <= deaths
    recovered = [a for a in logs["smooth"][56]["entities"] if a["id"] in ids]
    assert len(recovered) == 5
    assert all(a["state"] not in ("wilting", "withered") for a in recovered)
