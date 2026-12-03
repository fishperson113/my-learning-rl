from itertools import count

import numpy as np
from dataclasses import replace
from types import SimpleNamespace

from god_model.core.cultivation import Realm
from god_model.core.cultivators import CultivatorConfig, Cultivators
from god_model.core.utility import Choice, UtilityAI, nearby_paths


def settlement_world():
    terrain = np.zeros((3, 7), dtype=int)
    qi = np.full(terrain.shape, 200)
    config = CultivatorConfig(initial_mortals=((1,1,30),(1,1,30),(1,1,30),(3,1,30)),
                              civilization_enabled=True, mortal_ecology=True, mortal_food_only=True,
                              village_food_growth=4, cultivator_mana_only=True)
    world = Cultivators(qi, terrain, config, count(1).__next__)
    world.melee_range = 1
    world._promote(world.people[1], Realm.FOUNDATION)
    world._promote(world.people[4], Realm.FOUNDATION)
    return world, qi, terrain, UtilityAI(42)


def test_hauler_eats_last_ration_before_starving_then_spends_only_real_food():
    world, qi, terrain, util = settlement_world()
    for key in (1, 3, 4):
        world.people.remove(key)
    world.villages.clear()
    worker = world.people[2]
    worker.combat.hp = 1
    worker.satiety = 0
    world.civ.cargo[2] = 2
    initial = qi.sum() + worker.energy
    for _ in range(2):
        events = world.tick(qi, terrain, np.random.default_rng(0), utility=util)
        assert 2 in world.people and worker.combat.hp == 1
    assert world.civ.cargo.get(2, 0) == 0 and worker.satiety == 0
    events = world.tick(qi, terrain, np.random.default_rng(0), utility=util)
    assert any(e["type"] == "death" and e["cause"] == "starvation" for e in events)
    assert qi.sum() == initial


def test_farm_shares_finite_dry_soil_and_does_not_consume_qi_or_overfill():
    world, qi, terrain, _ = settlement_world()
    home = (1, 1)
    qi[home] = 0
    soil = np.zeros_like(qi)
    soil[home], soil[0, 2], soil[1, 2] = 1, 3, 7
    terrain[1, 2] = 1
    trees = SimpleNamespace(soil=soil)
    world.village_food[home] = 30
    before = qi.copy()
    world._settlements(qi, terrain, collect=False, trees=trees)
    assert world.village_food[home] == 32 and soil.sum() == 9
    world._settlements(qi, terrain, collect=False, trees=trees)
    assert soil.sum() == 9
    world.village_food[home] = 0
    world._settlements(qi, terrain, collect=False, trees=trees)
    assert world.village_food[home] == 2
    qi[home] = 999
    world._settlements(qi, terrain, collect=False, trees=trees)
    assert world.village_food[home] == 2 and soil[1, 2] == 7
    before[home] = 999
    np.testing.assert_array_equal(qi, before)


def test_late_acting_hungry_villager_can_claim_grain_when_field_feeds_all_three():
    from god_model.core.trees import TreeRules, Trees

    terrain = np.zeros((3, 3), dtype=int)
    qi = np.full(terrain.shape, 1000)
    ids = count(1).__next__
    world = Cultivators(qi, terrain, CultivatorConfig(
        initial_mortals=((1, 1, 6),) * 3, mortal_ecology=True, mortal_food_only=True,
        village_food_growth=4, mortal_initial_satiety=3, mortal_birth_satiety=23,
        civilization_enabled=True, goap_enabled=True), ids)
    trees = Trees(qi, terrain, TreeRules((), 1, 10, food_capacity=4), ids)
    trees.soil = np.full_like(qi, 50)
    stock = trees.soil.sum()
    for _ in range(16):
        world.tick(qi, terrain, np.random.default_rng(3), trees=trees, utility=UtilityAI(3))
    assert all(key in world.people and world.people[key].combat.hp == 10 for key in (1, 2, 3))
    assert sum(p.satiety for p in world.people.values()) + world.village_food[1,1] == 9 + stock - trees.soil.sum() - 48


def test_food_limited_hunter_can_follow_nearby_wounded_deer_and_consume_meat():
    from god_model.core.herbivores import HerbivoreRules, Herbivores
    from god_model.core.remains import Remains
    from god_model.core.trees import TreeRules, Trees

    terrain = np.zeros((1, 5), dtype=int)
    qi = np.full(terrain.shape, 20)
    ids = count(1).__next__
    world = Cultivators(qi, terrain, CultivatorConfig(
        initial_mortals=((0, 0, 7),), mortal_ecology=True, mortal_food_only=True,
        mortal_initial_satiety=1), ids)
    trees = Trees(qi, terrain, TreeRules((), 1, 8, food_capacity=2), ids)
    deer = Herbivores(qi, terrain, HerbivoreRules(((3, 0, 1),), max_hp=4, attack=1, defense=0), ids)
    world.remains = deer.remains = Remains(qi.shape)
    world.melee_range = 1
    hunter = world.people[1]
    animal = deer.population[2]
    animal.combat.hp = 2
    util = UtilityAI(13)
    world._utility_mortal_turn(qi, terrain, trees, 1, hunter, deer, None, util)
    assert hunter.x == 0  # Existing scenarios keep opportunistic hunting.
    trees.soil = np.zeros_like(qi)
    animal.combat.attack = 50
    world._utility_mortal_turn(qi, terrain, trees, 1, hunter, deer, None, util)
    assert hunter.x == 0  # A visibly lethal counterattack rules out a pursuit.
    animal.combat.attack = 1
    for _ in range(5):
        world._utility_mortal_turn(qi, terrain, trees, 1, hunter, deer, None, util)
    assert len(deer.population) == 0 and hunter.satiety > 1 and hunter.state == "scavenge"
    assert qi.sum() + hunter.energy + world.remains.total_energy == 100


def test_hungry_household_tends_commons_and_eats_before_hauling():
    from god_model.core.trees import TreeRules, Trees
    from god_model.core.civilization_goap import supply_order

    world, qi, terrain, utility = settlement_world()
    world.config = replace(world.config, goap_enabled=True, mortal_birth_satiety=16)
    worker = world.people[2]
    worker.satiety = 8
    home = worker.y, worker.x
    world.civ.begin()
    world._settlements(qi, terrain, collect=False)
    assert world.village_food[home] > 0
    tree = Trees(qi, terrain, TreeRules(((2, 1, 8),), uptake=1, capacity=12, food_capacity=10),
                 world.allocate_id)
    paths = nearby_paths(terrain, home)
    risks = dict.fromkeys(paths, 0)
    assert supply_order(world, worker, 2, paths, tree, risks) is None


def test_scattered_family_returns_to_cultivable_village_and_provisions_birth():
    world, qi, terrain, util = settlement_world()
    world.config = replace(world.config, goap_enabled=True, mortal_birth_satiety=16)
    world.people.remove(1)
    world.people.remove(4)
    worker, partner = world.people[2], world.people[3]
    worker.x, worker.age, worker.satiety = 4, 20, 22
    partner.age, partner.satiety = 20, 22
    for _ in range(3):
        world._utility_mortal_turn(qi, terrain, None, 2, worker, None, None, util)
    assert (worker.y, worker.x) == (1, 1)
    events = world._utility_mortal_turn(qi, terrain, None, 2, worker, None, None, util)
    assert any(event["type"] == "birth" for event in events)


def test_hungry_survivor_returns_to_empty_village_to_restart_fields():
    world, qi, terrain, util = settlement_world()
    world.config = replace(world.config, goap_enabled=True)
    for key in (1, 3, 4):
        world.people.remove(key)
    worker = world.people[2]
    worker.x, worker.satiety = 3, 2
    for _ in range(2):
        world._utility_mortal_turn(qi, terrain, None, 2, worker, None, None, util)
    assert (worker.y, worker.x) == (1, 1)
    world._settlements(qi, terrain, collect=False)
    world._utility_mortal_turn(qi, terrain, None, 2, worker, None, None, util)
    assert worker.satiety > 2


def test_opposing_sect_raid_and_repair_conserve_store():
    world, qi, terrain, util = settlement_world()
    terrain[1,3] = 2
    world._settlements(qi, terrain, collect=True)
    pos = 1,3
    sect, energy = world.sects[pos]
    assert world.civ.owners[sect] == "righteous"
    raider = world.people[1]
    raider.x = 3
    events = world._utility_cultivator_turn(qi, terrain, 1, raider, None, set(), None, util)
    assert events[0]["type"] == "sect_raid"
    assert events[0]["amount"] == energy
    damaged = next(site for site in world.entities() if site["id"]==sect)
    assert damaged["state"] == "damaged"
    assert damaged["energy"] == 0
    assert sum(site["energy"] for site in world.entities()) + qi.sum() == 4200
    world.civ.time += 14
    repairs = world._settlements(qi,terrain,collect=True)
    assert any(event["type"]=="sect_rebuild" for event in repairs)


def test_village_guard_blocks_damage_and_drain_until_departure():
    world, qi, terrain, util = settlement_world()
    pos = 1,1
    village = world.villages[pos]
    world.village_food[pos] = 16
    raider, guard = world.people[1], world.people[4]
    paths = nearby_paths(terrain,pos)
    event = world.civ.act(world,qi,1,raider,Choice("village_burn",1,target_id=village),util)[0]
    assert (event["type"],world.village_food[pos]) == ("village_burn",8)
    guard.x=1
    choices = list(world.civ.objectives(world,4,guard,paths,set()))
    defense=next(option for option in choices if option.action=="village_defend")
    assert world.civ.act(world,qi,4,guard,defense,util)[0]["type"] == "village_defend"
    world.civ.time += 6
    choices = list(world.civ.objectives(world,1,raider,paths,set()))
    assert not any(choice.action=="demonic_drain" for choice in choices)
    guard.x=3
    choices = list(world.civ.objectives(world,1,raider,paths,set()))
    drain=next(choice for choice in choices if choice.action=="demonic_drain")
    before = world.people[drain.target_id].energy, raider.energy
    event = world.civ.act(world,qi,1,raider,drain,util)[0]
    assert event["type"]=="demonic_drain" and event["amount"]==4
    assert (world.people[drain.target_id].energy,raider.energy) == (before[0]-4,before[1]+4)
    assert util.progress[1] == 4
    world.civ.time += 8
    assert any(event["type"]=="village_rebuild" for event in world._settlements(qi,terrain,collect=True))

def test_goap_hauler_plans_across_real_cells_and_resumes_from_cargo():
    from god_model.core.trees import TreeRules, Trees

    world, qi, terrain, utility = settlement_world()
    world.config = CultivatorConfig(initial_mortals=(), mortal_ecology=True, mortal_food_only=True,
                                    village_food_growth=4, civilization_enabled=True, goap_enabled=True)
    tree = Trees(qi, terrain, TreeRules(((4,1,8),), uptake=1, capacity=12, food_capacity=10),
                 world.allocate_id)
    worker = world.people[2]
    worker.x = 3
    worker.satiety = 26
    world.people[1].x = 0
    world.people[1].y = 0
    world.village_food[(1,1)] = 0
    stages = []
    for _ in range(8):
        events = world._utility_mortal_turn(qi, terrain, tree, 2, worker, None, None, utility)
        record = next(item for item in world.entities() if item["id"] == 2)
        stages.append(record.get("plan_step"))
        if any(event["type"] == "deposit_food" for event in events):
            break
    assert all(stage in stages for stage in ("reach_tree","harvest_food","reach_store","deposit_food"))
    assert world.village_food[(1,1)] > 0 and world.civ.cargo.get(2,0) == 0


def test_goap_lost_raid_target_and_emergency_stop_old_plan():
    world, qi, terrain, util = settlement_world()
    world.config = CultivatorConfig(initial_mortals=(), civilization_enabled=True, goap_enabled=True,
                                    cultivator_mana_only=True)
    terrain[1,3] = 2
    world._settlements(qi, terrain, collect=True)
    world.people[1].x = 0
    raider = world.people[1]
    world._utility_cultivator_turn(qi, terrain, 1, raider, None, set(), None, util)
    record = next(item for item in world.entities() if item["id"] == 1)
    assert record["plan_goal"] == "sect_raid" and record["plan_step"] == "reach_site"
    world.sects.clear()
    raider.combat.hp = 1
    events = world._utility_cultivator_turn(qi, terrain, 1, raider, None, set(), None, util)
    assert not any(event["type"] == "sect_raid" for event in events)
    record = next(item for item in world.entities() if item["id"] == 1)
    assert record.get("plan_goal") != "sect_raid"


def test_wounded_guard_reaches_intact_village_before_recovering():
    world, qi, terrain, util = settlement_world()
    world.config = replace(world.config, goap_enabled=True)
    world.people.remove(1)
    guard = world.people[4]
    guard.combat.hp = 1
    energy_before = qi.sum() + guard.energy
    stages = []
    for _ in range(3):
        world.civ.begin()
        events = world._utility_cultivator_turn(qi, terrain, 4, guard, None, set(), None, util)
        stages.append(world.civ.plans[4][1])
    assert stages == ["reach_site", "reach_site", "recover"]
    assert events[0]["hp_gained"] == 2 and events[0]["target_id"] == world.villages[1, 1]
    assert qi.sum() + guard.energy == energy_before

def test_civilization_settlement_requires_sustained_residence_away_from_village():
    world, qi, terrain, _ = settlement_world()
    for person in world.people.values():
        person.realm=None
        person.x=6
    for _ in range(2):
        world.civ.begin()
        assert not any(e["type"]=="village_found" for e in world._settlements(qi,terrain,collect=False))
        assert not any(e["type"]=="village_found" for e in world._settlements(qi,terrain,collect=True))
    world.civ.begin()
    assert any(e["type"]=="village_found" for e in world._settlements(qi,terrain,collect=False))
    assert (1,1) in world.villages and (1,6) in world.villages

def test_foundation_cultivator_seeks_a_real_site_and_records_sect_owner():
    world, qi, terrain, util = settlement_world()
    world.config = CultivatorConfig(civilization_enabled=True,goap_enabled=True,cultivator_mana_only=True)
    keeper = world.people[4]
    for key in [1,2,3]:
        world.people.remove(key)
    terrain[1,6] = 2
    events=[]
    for _ in range(4):
        world.civ.begin()
        events += world._utility_cultivator_turn(qi,terrain,4,keeper,None,set(),None,util)
        assert world.civ.plans.get(4, (None,))[0] == "found_sect"
        events += world._settlements(qi,terrain,collect=True)
        if world.sects:
            break
    site=next(event for event in events if event["type"]=="sect_found")
    assert site["founder_id"] == 4 and world.civ.owners[site["id"]] == "righteous"
    assert keeper.x >= 5


def test_two_opposing_sects_exchange_a_raid_on_the_map():
    world, qi, terrain, util = settlement_world()
    world.config = CultivatorConfig(civilization_enabled=True,goap_enabled=True,cultivator_mana_only=True)
    world.people[4].x = 6
    terrain[1, 1] = terrain[1, 6] = 2
    world._settlements(qi,terrain,collect=True)
    home = world.sects[(1,1)][0]
    target = world.sects[(1,6)][0]
    assert world.civ.owners[home] == "demonic" and world.civ.owners[target] == "righteous"
    # The hostile compound survives its founder leaving to guard a village.
    world.people[4].x = 4
    world.people[4].y = 2
    events = []
    for _ in range(9):
        world.civ.begin()
        events.extend(world._utility_cultivator_turn(qi,terrain,1,world.people[1],None,{4},None,util))
        if any(event["type"] == "sect_raid" for event in events):
            break
    assert any(event["type"] == "sect_raid" and event["target_id"] == target and
               event["attacker_id"] == 1 for event in events)
    assert home not in world.civ.repair_at and target in world.civ.repair_at
