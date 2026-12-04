import json

from scripts.film_formation import record


def test_volleys_cost_qi_and_resolve_against_the_aimed_cell(tmp_path):
    path = tmp_path / "battle.jsonl"
    record(path)
    with path.open() as stream:
        next(stream)
        frames = [json.loads(line) for line in stream]
    tracking = []
    outcomes = set()
    witnesses = set()
    for prior, frame in zip(frames, frames[1:]):
        shots = [e for e in prior["events"] if e["type"] == "qi_volley"]
        impacts = [e for e in frame["events"] if e["type"] == "volley_impact"]
        assert [(e["id"], e["target_id"], e["aim_x"], e["aim_y"]) for e in shots] == [
            (e["id"], e["target_id"], e["x"], e["y"]) for e in impacts
        ]
        assert all(e["amount"] > 0 for e in shots)
        actors = {a["id"]: a for a in frame["entities"]}
        for event in frame["events"]:
            if event["type"] == "volley_impact":
                outcomes.add(event["hit"])
                assert (event["damage"] > 0) == event["hit"]
            if event["type"] == "battle_alarm" and event["id"] in actors:
                witnesses.add(actors[event["id"]]["kind"])
                assert (
                    abs(event["x"] - event["from_x"])
                    + abs(event["y"] - event["from_y"])
                    <= 1
                )
            if event["type"] == "formation_step":
                tracking.append(event)
    assert outcomes == {True, False}
    assert witnesses >= {"mortal", "herbivore"}
    assert any(s["dodge"] for s in tracking)
    assert len({(s["x"], s["y"]) for s in tracking}) >= 4
    assert len({f["total_energy"] for f in frames}) == 1
    assert any(e.get("cause") == "tribulation" for e in frames[20]["events"])
