from god_model.core import CultivatorConfig, GridCore, TerrainRules


def test_village_founded_and_abandoned_when_last_mortal_awakens():
    core = GridCore(
        [[0]], [[120]], seed=42,
        cultivators=CultivatorConfig(initial_mortals=((0, 0, 20), (0, 0, 20)),
                                    mortal_ecology=True, village_minimum=2,
                                    awaken_per_million=1_000_000),
    )
    first = core.step()
    assert {"village_found", "village_abandon", "awaken"} <= {
        event["type"] for event in first["events"]
    }
    assert all(entity["kind"] == "cultivator" for entity in first["entities"])
    assert core.total_energy == 120


def test_sect_collects_and_releases_its_store_on_landslide():
    core = GridCore(
        [[2, 0]], [[500, 500]], seed=42,
        rules=TerrainRules(decision_interval=1, vein_high=600, water_high=0, water_low=0, dwell=1),
        cultivators=CultivatorConfig(initial_mortals=((1, 0, 60),),
                                    mortal_ecology=True, awaken_per_million=1_000_000),
    )
    core.step()
    core.step()
    founded = core.step()
    assert any(entity["kind"] == "sect" and entity["energy"] > 0 for entity in founded["entities"])
    result = core.step({"type": "change_terrain", "region": [1, 0, 1, 1], "target": "water"})
    assert not result["entities"]
    assert any(event["type"] == "sect_abandon" for event in result["events"])
    assert core.qi.sum() == core.total_energy == 1000
