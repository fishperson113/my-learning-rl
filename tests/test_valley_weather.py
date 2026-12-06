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

def test_browsed_buds_are_finite_and_delay_the_same_tree_in_spring():
    intact, bitten = valley(), valley()
    for core in (intact, bitten):
        tree, sky = core._trees, core.weather
        sky.season = "autumn"
        tree.grow(core.qi)
        sky.season, sky.leaf_fraction = "winter", 0
        tree.grow(core.qi)
        assert tree.buds[1,1] == 3 and tree.food[1,1] == 0
    tree = bitten._trees
    assert tree.browse_buds((1,1), 8) == 3
    assert tree.browse_buds((1,1), 8) == 0
    for core in (intact, bitten):
        core.weather.season, core.weather.leaf_fraction = "spring", .5
        core.weather.temperature, core.weather.daylight = 15, .9
        core._trees.grow(core.qi)
    assert intact._trees.food[1,1] > tree.food[1,1]
    for _ in range(12):
        tree.energy[1,1] -= 1
        bitten.qi[1,1] += 1
        tree.grow(bitten.qi)
    assert tree.food[1,1] > 0 and tree.bud_debt[1,1] == 0


def test_crop_harvest_uses_only_ripe_grain_and_restarts():
    from types import SimpleNamespace
    from god_model.core.crops import Crops
    from god_model.core.settlement_life import field_food
    terrain = np.zeros((3,3), dtype=int)
    soil = np.full((3,3), 3)
    sky = ValleyWeather(soil.shape, 71)
    sky.temperature = sky.soil_temperature = 18
    sky.daylight = 1.
    crops = sky.crops = Crops()
    cell = (1,1)
    village = SimpleNamespace(resources=None, villages={cell: 1})
    for _ in range(47):
        crops.advance(village,sky,terrain,soil)
        assert field_food(cell,terrain,None,soil,12,harvest=True,weather=sky) == 0
    crops.advance(village,sky,terrain,soil)
    assert field_food(cell,terrain,None,soil,5,harvest=True,weather=sky) == 5
    assert crops.food(cell,12,True) == 7
    assert crops.food(cell,12,True) == 0 and soil.sum() == 15

def test_weather_moves_existing_qi_down_pressure_gradient():
    result = {}
    for kind in ("storm", "wind", "rain", "clear", "fog", "snow"):
        core = GridCore([[0,0,0]], [[0,120,0]], seed=16, rules=TerrainRules(weather_enabled=True))
        core.weather.start(kind,0,"natural")
        if kind == "storm":
            core.weather.kind = kind
            core.weather.storm_qi = core.weather.storm_capacity
        core._diffuse()
        assert core.qi.sum() == 120 and core.qi.min() >= 0
        result[kind] = core.qi[0,0]
    assert result["storm"] > result["wind"] > result["rain"] > result["clear"] > result["fog"] == result["snow"]

@pytest.mark.parametrize("front,season", [("storm",1),("blizzard",3),("dust_storm",0)])
def test_front_lives_on_ambient_qi_and_returns_it(front, season):
    peaks = []
    for initial in (0, 1, 90):
        air = np.full((3,3),initial)
        sky = ValleyWeather(air.shape,16)
        start = season * sky.season_length
        sky.start(front,start,"heaven")
        peak = 0
        for tick in range(start,start+sky.duration):
            sky.advance(tick, air)
            peak = max(peak, sky.storm_qi)
            assert air.sum() + sky.storm_qi == 9*initial and air.min() >= 0
            assert (sky.kind == front) == (sky.storm_qi >= sky.formation_qi)
        if initial == 90:
            assert sky.storm_qi >= sky.formation_qi
        peaks.append(peak)
    assert peaks[0] == 0 < peaks[1] < sky.formation_qi < peaks[2]


def test_interrupted_front_refunds_reserve_and_out_of_season_call_is_atomic():
    core = GridCore([[0]*5]*5,[[100]*5]*5,seed=71,
                    rules=TerrainRules(weather_enabled=True,decision_interval=1))
    with pytest.raises(ValueError):
        core.step(dict(type="change_weather",target="blizzard"))
    assert core.total_energy == 2500 and core.tick == 0
    core.step(dict(type="change_weather",target="dust_storm"))
    core.step()
    assert core.weather.storm_qi and core.total_energy == 2500
    core.step(dict(type="change_weather",target="clear"))
    assert core.weather.storm_qi == 0 and core.qi.sum() == 2500

def test_wind_carries_same_front_across_a_dry_boundary_and_back_to_rich_air():
    sky = ValleyWeather((56,96),16)
    air = np.full((56,96),100)
    air[:,53:74] = 0
    sky.start("dust_storm",0,"heaven")
    budget = air.sum()
    history = []
    for t in range(sky.duration + 14):
        before = sky.storm_qi
        sky.advance(t,air)
        assert sky.storm_qi == before + sky.drawn - sky.returned
        assert sky.storm_qi + air.sum() == budget
        if t:
            assert sky.center == tuple(a+b for a,b in zip(sky.previous_center,sky.wind))
        history.append((sky.center,sky.phase,sky.storm_qi,sky.drawn))
    assert history[0][0][1] < 53 < history[12][0][1]
    assert any(b[1]=="fading" and b[2]<a[2] and b[3]==0 for a,b in zip(history,history[1:]))
    assert history[-1][2] > history[25][2] > 0 and sky.start_tick == 0

def test_starved_storm_expires_when_its_last_qi_disperses():
    sky = ValleyWeather((8,200),16)
    air = np.zeros((8,200),dtype=int)
    sky.front = sky.kind = "dust_storm"
    sky.center, sky.wind, sky.storm_qi = (4,4), (0,1), 45
    for t in range(1,40):
        sky.advance(t,air)
        assert int(air.sum()) + sky.storm_qi == 45
        if sky.front == "cloudy":
            break
    assert sky.storm_qi == 0 and sky.phase == "quiet"


def test_river_ice_thaws_gradually_and_only_covers_water():
    sky = ValleyWeather((3,5),16)
    terrain = np.array([[0,1,1,1,0]]*3)
    sky.start("clear",576,"natural")
    for t in range(576,588):
        sky.advance(t,terrain=terrain)
    frozen = sky.ice.copy()
    assert frozen[1,1] > frozen[1,2] > 0 and not frozen[:,0].any()
    sky.start("clear",768,"natural")
    sky.advance(768,terrain=terrain)
    assert 0 < sky.ice[1,1] < frozen[1,1]
    for t in range(769,788):
        sky.advance(t,terrain=terrain)
    assert not sky.ice.any()

def test_wind_moves_light_remnants_with_their_food_qi_and_indexes():
    from god_model.core.remains import Remains
    sky = ValleyWeather((5,7),16)
    sky.center, sky.wind, sky.storm_qi = (2,2),(0,1),80
    remains = Remains((5,7))
    remains.deposit("tree",2,2,9,3,forage=1)
    remains.deposit("herbivore",2,3,7,4)
    remains.deposit("tree",2,1,8,24)
    moves = remains.blow(sky,(5,7))
    assert [e["id"] for e in moves] == [1,2]
    assert remains.available("forage",2,2)==0 and remains.available("forage",2,3)==1
    assert remains.available("meat",2,3)==0 and remains.available("meat",2,4)==4
    assert remains.take("meat",2,4,4)==(4,7) and remains.total_energy==17

def test_same_mortal_and_deer_goals_replan_across_ice_or_around_it():
    from god_model.core.utility import UtilityAI, nearby_paths
    terrain = np.zeros((5,9),dtype=int)
    terrain[2,2:7] = 1
    sky = ValleyWeather(terrain.shape,16)
    ai = UtilityAI(16)
    ai.weather = sky
    for i,actor,x in ((1,"mortal",2),(2,"herbivore",6),(3,"predator",2)):
        pos,goal = (3,x),(1,x)
        ai.guide(i,goal,expires_at=20)
        for thickness,temp,length in ((12,-2,2),(13,5,4),(14,5,2),(0,5,4)):
            sky.ice[terrain==1] = thickness
            sky.temperature = temp
            sky.refresh_routes(terrain)
            travel = sky.passage(terrain)
            distance,step = nearby_paths(travel,pos)[goal]
            assert distance == length
            assert ai.choose(i,travel,pos,[],actor).step == step
    assert terrain[2,2] == 1


def test_mortal_stranded_on_thinning_ice_can_step_ashore():
    from god_model.core.utility import UtilityAI,Choice
    terrain = np.array([[0,1,1,1,0]])
    sky = ValleyWeather(terrain.shape,16)
    sky.ice[terrain==1] = 10
    sky.temperature = 5
    sky.refresh_routes(terrain)
    ai = UtilityAI(16)
    ai.weather = sky
    first = ai.choose(2,sky.passage(terrain),(0,2),[Choice("idle",1.)],"mortal")
    second = ai.choose(2,sky.passage(terrain),first.step,[Choice("idle",1.)],"mortal")
    assert first.action == second.action == "leave_ice" and terrain[second.step] == 0
