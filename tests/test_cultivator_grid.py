from god_model.core import GridCore, TerrainRules
from god_model.core.cultivators import CultivatorConfig


def world(energy):
    return GridCore(
        [[0, 0]], [[150, 150]], seed=42,
        rules=TerrainRules(decision_interval=1),
        cultivators=CultivatorConfig(initial_mortals=((0, 0, energy),),
                                    awaken_per_million=1_000_000),
    )


def test_cultivation_updates_reserve_and_stats_only_on_breakthrough():
    core = world(32)
    first = core.step()
    assert first["entities"][0]["kind"] == "cultivator"
    assert first["entities"][0]["realm"] == "qi_refining"
    second = core.step()
    assert second["entities"][0]["energy"] > first["entities"][0]["energy"]
    assert second["entities"][0]["attack"] == first["entities"][0]["attack"]
    third = core.step()
    assert third["entities"][0]["realm"] == "foundation"
    assert third["entities"][0]["attack"] > second["entities"][0]["attack"]
    assert core.total_energy == 300


def test_tribulation_bursts_or_absorbs_without_advancing_realm():
    action = {"type": "tribulation", "region": [0, 0, 2, 1]}
    for energy, survived in ((20, False), (45, True)):
        core = world(energy)
        core.step()
        tick = core.step(action)
        outcome = next(event for event in tick["events"] if event["type"] == "tribulation_result")
        assert outcome["survived"] is survived
        if survived:
            assert tick["entities"][0]["realm"] == "qi_refining"
        else:
            assert not tick["entities"]
            assert any(event["type"] == "energy_burst" for event in tick["events"])
        assert core.total_energy == 300


def test_duel_uses_mana_and_releases_qi_on_mutual_defeat():
    core = GridCore(
        [[3]], [[300]], seed=42,
        rules=TerrainRules(vein_low=0),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 20), (0, 0, 20)),
            awaken_per_million=1_000_000, max_hp=(5, 10, 20),
        ),
    )
    core.step()
    result = core.step()
    assert not result["entities"]
    assert [event["amount"] for event in result["events"] if event["type"] == "energy_burst"] == [15, 15]
    assert core.qi.item() == core.total_energy == 300
