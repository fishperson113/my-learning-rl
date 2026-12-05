import numpy as np
import pytest

from god_model.core.grid import GridCore, TerrainRules
from god_model.core.trees import TreeRules
from god_model.core.weather import ValleyWeather


def valley():
    return GridCore([[0, 0], [0, 0]], [[40, 40], [40, 40]], seed=3404,
                    rules=TerrainRules(weather_enabled=True, decision_interval=1),
                    trees=TreeRules(((1, 1, 8),), 3, 16, food_capacity=12,
                                    soil_fertility=((8, 8), (8, 8))))


def test_local_rain_extinguishes_without_refunding_damage_or_creating_qi():
    wet, dry = valley(), valley()
    for world in (wet, dry):
        assert world._trees.scorch(1, 1, 8)
    order = dict(type="call_rain", region=[1, 1, 1, 1])
    record = wet.step(order)
    control = dry.step()
    assert record["total_energy"] == control["total_energy"] == 160
    assert any(e["type"] == "rain_quenched" for e in record["events"])
    assert not any(e["type"] == "rain_quenched" for e in control["events"])
    assert wet._trees.food[1, 1] == dry._trees.food[1, 1]
    assert wet.weather.wet[1, 1] > dry.weather.wet[1, 1]
    assert wet.weather.wet[0, 0] == dry.weather.wet[0, 0]
    before = wet.qi.copy()
    with pytest.raises(ValueError, match="clear skies"):
        wet.step(order)
    np.testing.assert_array_equal(before, wet.qi)


def test_natural_showers_repeat_and_night_drains_moisture_more_slowly():
    a, b = (ValleyWeather((12, 12), 117) for _ in range(2))
    showers = []
    for tick in range(a.cycle):
        a.advance(tick)
        b.advance(tick)
        assert a.snapshot(tick) == b.snapshot(tick)
        showers.extend(a.regions)
    assert showers and all(r["source"] == "natural" for r in showers)
    assert a.light(20) == 1 and a.light(68) == 0
    for start, expected in ((15, 2), (63, 3)):
        weather = ValleyWeather((1, 1), 117)
        weather.next_shower = 999
        for tick in range(start, start+6):
            weather.advance(tick)
        assert weather.wet.item() == expected


def test_wet_soil_releases_existing_minerals_and_daylight_affects_leaves():
    wet, dry = valley(), valley()
    for core in (wet, dry):
        core._trees.soil.fill(0)
    wet.weather.start([0,0,2,2], 0, "heaven")
    for core in (wet, dry):
        core.weather.advance(0)
        stock = core._trees.soil + core._trees.subsoil
        core._trees._cycle_soil(core.terrain)
        np.testing.assert_array_equal(stock, core._trees.soil + core._trees.subsoil)
    assert wet._trees.soil.sum() > dry._trees.soil.sum()
    for core, light in ((wet, 1), (dry, 0)):
        core.weather.wet.fill(0)
        core.weather.daylight = light
        core._trees.soil.fill(8)
        core._trees.food.fill(0)
        core._trees.grow(core.qi)
    assert wet._trees.food.sum() == 1 and dry._trees.food.sum() == 0
