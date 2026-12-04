from god_model.env.scenario import build_world
from god_model.env.village_chronicle import VillageChronicle


def test_chronicle_accepts_core_frames_and_keeps_original_return_date():
    world = build_world({"generator": "resource-valley-v1"}, seed=3701)
    chronicle = VillageChronicle()
    frame = world.step()
    chronicle.observe(frame)
    site = dict(
        id=17,
        kind="village",
        state="active",
        x=2,
        y=3,
        food=1,
        incoming={"food": 4},
        harvest_available=8,
    )
    chronicle = VillageChronicle()
    returns = []
    for tick in range(33):
        events = [{"type": "village_support", "x": 2, "y": 3}] if tick < 4 else []
        if tick == 8:
            events.append(
                dict(type="resource_delivery", site_id=17, item="food", amount=4)
            )
        notes = chronicle.observe(
            dict(t=tick, entities=[site] if tick < 32 else [], events=events)
        )
        returns.extend(n for n in notes if n["stage"] == "return")
    assert [(n["elapsed"], n["delivered"], n["present"]) for n in returns] == [
        (12, 4, True),
        (32, 4, False),
    ]
