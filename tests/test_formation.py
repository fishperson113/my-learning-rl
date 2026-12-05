import json

from scripts.film_formation import record


def test_ranged_and_melee_fighters_share_a_field(tmp_path):
    path = tmp_path / "battle.jsonl"
    record(path)
    with path.open() as stream:
        next(stream)
        frames = [json.loads(line) for line in stream]
    tracking = []
    outcomes = set()
    witnesses = set()
    for frame in frames:
        for event in frame["events"]:
            if event["type"] == "qi_volley":
                assert event["amount"] > 0
            elif event["type"] == "bullet_travel":
                assert (
                    max(
                        abs(event["aim_x"] - event["x"]),
                        abs(event["aim_y"] - event["y"]),
                    )
                    <= 4
                )
            elif event["type"] == "blade_windup":
                assert (
                    abs(event["aim_x"] - event["x"]) + abs(event["aim_y"] - event["y"])
                    <= 1
                )
        actors = {a["id"]: a for a in frame["entities"]}
        for event in frame["events"]:
            if event["type"] in {"volley_impact", "blade_impact"}:
                outcomes.add((event["type"], event["hit"]))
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
    assert any(
        step.get("maneuver") == "flank"
        and step["x"] != step["from_x"]
        and step["y"] != step["from_y"]
        for step in tracking
    )
    retreats = 0
    for prior, frame in zip(frames, frames[1:]):
        hits = {
            (e["victim_id"], e["id"])
            for e in prior["events"]
            if e["type"] == "blade_impact" and e["hit"]
        }
        for step in frame["events"]:
            if step.get("maneuver") not in {"retreat", "recover"}:
                continue
            assert (step["id"], step["target_id"]) in hits
            assert not any(
                e["type"] in {"qi_volley", "blade_windup"} and e["id"] == step["id"]
                for e in frame["events"]
            )
            if step["maneuver"] == "retreat":
                old = abs(step["from_x"] - step["threat_x"]) + abs(
                    step["from_y"] - step["threat_y"]
                )
                new = abs(step["x"] - step["threat_x"]) + abs(
                    step["y"] - step["threat_y"]
                )
                assert new > old
                retreats += 1
    assert retreats > 0
    assert outcomes == {
        (kind, hit)
        for kind in ("blade_impact", "volley_impact")
        for hit in (True, False)
    }
    assert witnesses >= {"mortal", "herbivore"}
    assert any(s["dodge"] for s in tracking)
    assert len({(s["x"], s["y"]) for s in tracking}) >= 4
    assert len({f["total_energy"] for f in frames}) == 1
    assert any(e.get("cause") == "tribulation" for e in frames[20]["events"])


def test_bolt_can_be_intercepted_before_aimed_cell():
    from types import SimpleNamespace
    import numpy as np
    from god_model.core.skirmish import Skirmish, flight_path

    target = SimpleNamespace(
        y=0, x=6, realm=1, combat=SimpleNamespace(hp=9, alive=True)
    )
    blocker = SimpleNamespace(
        y=0, x=5, realm=1, combat=SimpleNamespace(hp=9, alive=True)
    )
    world = SimpleNamespace(people={3: target, 5: blocker})
    terrain = np.zeros((1, 7), dtype=int)
    qi = np.zeros_like(terrain)
    shot = dict(
        caster=2,
        target=3,
        source=(0, 0),
        aim=(0, 6),
        blade=False,
        mana=3,
        damage=4,
        path=flight_path((0, 0), (0, 6)),
    )
    flight = []
    sim = Skirmish()
    first = sim.land(world, terrain, qi, [shot], flight)
    assert [e["type"] for e in first] == ["bullet_travel"]
    assert qi.sum() == 0 and len(flight) == 1
    second = sim.land(world, terrain, qi, flight, [])
    assert second[-1]["victim_id"] == 5 and second[-1]["x"] == 5
    assert target.combat.hp == 9 and blocker.combat.hp == 5 and qi[0, 5] == 3


def test_cliff_screens_alarm_and_stops_a_bolt_on_the_approach_side():
    from types import SimpleNamespace
    import numpy as np
    from god_model.core.relief import Relief
    from god_model.core.skirmish import Skirmish, flight_path, visible

    terrain = np.zeros((1, 8), dtype=int)
    qi = np.zeros_like(terrain)
    sim = Skirmish()
    sim.relief = Relief(np.array([[0, 0, 0, 0, 0, 2, 2, 2]]))
    assert not visible(terrain, (0, 4), (0, 6), sim.relief)
    target = SimpleNamespace(y=0, x=6, realm=1, combat=SimpleNamespace(hp=9, alive=True))
    world = SimpleNamespace(people={3: target})
    shot = dict(caster=2, target=3, source=(0, 0), aim=(0, 6), blade=False,
                mana=3, damage=4, path=flight_path((0, 0), (0, 6)))
    flying = []
    sim.land(world, terrain, qi, [shot], flying)
    assert len(flying) == 1 and qi.sum() == 0
    sim.shots = [dict(source=(0, 3), aim=(0, 4))]
    assert sim.flee(terrain, 3, target) is None
    following = []
    impact = sim.land(world, terrain, qi, flying, following)[-1]
    assert not following and not impact["hit"] and impact["blocked_by"] == "terrain"
    assert impact["x"] == 4 and qi[0, 4] == qi.sum() == 3 and target.combat.hp == 9

def test_fog_interrupts_contact_and_leaves_launched_shots_in_flight(tmp_path):
    path = tmp_path / "fog.jsonl"
    record(path,71,strike_at=None,fog_at=2)
    with path.open() as stream:
        next(stream)
        frames = [json.loads(line) for line in stream]
    lost = {e["id"] for e in frames[2]["events"] if e["type"] == "fog_contact_lost"}
    assert lost and any(e["type"] == "qi_volley" for e in frames[1]["events"])
    assert all(e["id"] not in lost for e in frames[2]["events"] if e["type"] == "qi_volley")
    assert any(e["type"] == "bullet_travel" for e in frames[2]["events"])
