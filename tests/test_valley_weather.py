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


def test_global_rain_extinguishes_without_refunding_damage_or_creating_qi():
    wet, dry = valley(), valley()
    for world in (wet, dry):
        assert world._trees.scorch(1, 1, 8)
    order = dict(type="change_weather", target="rain")
    record = wet.step(order)
    control = dry.step()
    assert record["total_energy"] == control["total_energy"] == 160
    assert any(e["type"] == "rain_quenched" for e in record["events"])
    assert not any(e["type"] == "rain_quenched" for e in control["events"])
    assert wet._trees.food[1, 1] == dry._trees.food[1, 1]
    assert wet.weather.wet[1, 1] > dry.weather.wet[1, 1]
    assert wet.weather.wet[0, 0] > dry.weather.wet[0, 0]
    before = wet.qi.copy()
    with pytest.raises(ValueError, match="different sky"):
        wet.step(order)
    np.testing.assert_array_equal(before, wet.qi)


def test_natural_showers_repeat_and_night_drains_moisture_more_slowly():
    a, b = (ValleyWeather((12, 12), 117) for _ in range(2))
    showers = []
    for tick in range(a.cycle*8):
        a.advance(tick)
        b.advance(tick)
        assert a.snapshot(tick) == b.snapshot(tick)
        showers.extend(a.snapshot(tick)["rain"])
    assert showers and all(r["source"] == "natural" for r in showers)
    assert a.light(20) == 1 and a.light(68) == 0
    for start, expected in ((15, 2), (63, 3)):
        weather = ValleyWeather((1, 1), 117)
        weather.next_front = 999
        for tick in range(start, start+6):
            weather.advance(tick)
        assert weather.wet.item() == expected


def test_wet_soil_releases_existing_minerals_and_daylight_affects_leaves():
    wet, dry = valley(), valley()
    for core in (wet, dry):
        core._trees.soil.fill(0)
    wet.weather.start("rain", 0, "heaven")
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

def test_summer_snow_stops_harvest_and_melt_releases_water():
    from god_model.core.settlement_life import field_food
    core = valley()
    sky = core.weather
    sky.start("snow", 210, "heaven")
    for t in range(210, 222):
        sky.advance(t)
    assert sky.season == "summer" and sky.temperature < 0 and sky.snowpack == 12
    soil = core._trees.soil.copy()
    assert field_food((0,0),core.terrain,core.qi,soil,4,harvest=True,weather=sky) == 0
    np.testing.assert_array_equal(soil, core._trees.soil)
    sky.start("clear", 222, "heaven")
    for t in range(222, 234):
        sky.advance(t)
    assert sky.snowpack == 0 and sky.wet.min() > 0
    assert field_food((0,0),core.terrain,core.qi,soil,4,harvest=True,weather=sky) == 4
    assert int((core._trees.soil - soil).sum()) == 4


def test_night_changes_a_real_choice_and_emergency_still_wins():
    from god_model.core.utility import UtilityAI, Choice
    core = valley()
    ai = UtilityAI(7)
    ai.weather = core.weather
    options = [Choice("cultivate",.5),Choice("seek_qi",.6,step=(0,1))]
    for tick, expected in ((20,"seek_qi"),(68,"cultivate")):
        ai.weather.advance(tick)
        assert ai.choose(2,core.terrain,(0,0),options,"cultivator").action == expected
    cover = ai.refuge({(0,0):(0,(0,0)),(0,1):(1,(0,1))}, lambda q:q==(0,1), .9)
    assert cover[0].step == (0,1)
    assert ai.choose(1,core.terrain,(0,0),cover+[Choice("flee",1.1)],"herbivore").action == "flee"


def test_bare_tree_keeps_wood_and_qi_but_sheds_edible_leaves_to_litter():
    from god_model.core.remains import Remains
    core = valley()
    t = core._trees
    t.remains = Remains(t.ids.shape)
    stock = int(t.food.sum())
    core.weather.season = "winter"
    core.weather.leaf_fraction = 0
    core.weather.temperature = 3
    wood = t.wood.copy()
    t.grow(core.qi)
    assert t.food.sum() == 0 and int(t.remains.humus.sum()) == stock
    assert t.ids[1,1] and t.energy[1,1] and not t.winter_shelter((1,1))
    np.testing.assert_array_equal(t.wood,wood)
    t.ids[1,1] = 3
    assert t.winter_shelter((1,1))
    assert t.entities()[0]["tree_variant"] == 3


def test_cold_front_root_lag_and_slow_decay():
    from god_model.core.remains import Remains
    sky = ValleyWeather((1,1), 2)
    winter = 3 * sky.season_length
    sky.start("rain",winter,"heaven")
    sky.advance(winter)
    assert sky.temperature < 0 < sky.soil_temperature
    assert sky.snowpack == 1 and not sky.rain.any()
    assert sky.snapshot(winter)["snowfall"]
    sky.soil_temperature = -1
    pile = Remains((1,1))
    qi = np.array([[0]])
    pile.deposit("predator",0,0,20,15)
    for _ in range(20):
        pile.advance(qi,sky)
    assert pile.total_energy > 0 and pile.total_energy + qi.item() == 20
    sky.soil_temperature = 8
    for _ in range(20):
        pile.advance(qi,sky)
    assert not pile.piles and qi.item() == 20 and pile.humus.item() == 15


def test_winter_shrinks_feeding_day_and_dormancy_persists_through_midwinter_warmth():
    sky = ValleyWeather((1,1), 1)
    summer = sky.season_length + sky.cycle//2
    winter = 3*sky.season_length + sky.cycle//2
    assert sum(sky.light(t)>.4 for t in range(winter,winter+96)) < sum(sky.light(t)>.4 for t in range(summer,summer+96))
    sky.start("heat",winter,"heaven")
    sky.advance(winter)
    assert sky.temperature > 0 and sky.leaf_fraction == 0
    sky.advance(4*sky.season_length+12)
    assert 0 < sky.leaf_fraction < 1
