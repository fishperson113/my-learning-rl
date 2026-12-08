"""Small accessible valley for testing funded construction independently of population balance."""

import pytest

from god_model.core import CultivatorConfig, GridCore, TerrainRules, TreeRules
from god_model.core.cultivation import Realm


def stocked_world(seed=12, enabled=True):
    terrain = [[0] * 15 for _ in range(11)]
    terrain[6][10] = 2
    people = [(3, 4, 30)] * 4 + [(10, 5, 36)] * 3
    woods = [(x, y, 12) for x in (2, 3, 4, 8, 9, 10, 11, 12) for y in (2, 7, 8)]
    config = CultivatorConfig(
        initial_mortals=tuple(people),
        civilization_enabled=True,
        mortal_ecology=True,
        goap_enabled=True,
        village_food_growth=4,
        mortal_food_only=True,
        mortal_initial_satiety=25,
        mortal_birth_threshold=28,
        cultivator_mana_only=True,
        mortal_passive_mana=True,
        settlement_resources=enabled,
    )
    world = GridCore(
        terrain,
        [[180] * 15 for _ in range(11)],
        seed=seed,
        rules=TerrainRules(utility_ai_enabled=True, remains_enabled=True),
        cultivators=config,
        trees=TreeRules(
            tuple(woods),
            2,
            24,
            lifespan=None,
            food_capacity=20,
            soil_fertility=tuple((16,) * 15 for _ in range(11)),
        ),
    )
    group = world._cultivators
    # Only one faction at the sect; their realm is a controlled initial condition.
    for key, p in group.people.items():
        if p.x == 10 and key % 2 == 0:
            group._promote(p, Realm.FOUNDATION)
    if group.resources:
        group.resources.stone.fill(0)
        for pos in [(3, 4), (6, 10)]:
            group.resources.stone[pos] = 30
        group.resources.initial_stone = 60
    return world


def test_village_catchment_respects_river_and_existing_settlements():
    world = stocked_world()
    goods = world._cultivators.resources
    goods.terrain[:, 7] = 1
    goods.claim((4, 6), "village", goods.terrain, "", [])
    assert goods._village_plot((4, 5)) is None
    home, field = goods._village_plot((4, 8))
    assert home[1] > 7 and field[1] > 7
    assert abs(home[0] - field[0]) + abs(home[1] - field[1]) == 1
    assert not goods.trees.ids[home] and not goods.trees.ids[field]


def test_one_delivery_funds_only_one_house_and_reserves_its_ground():
    world = stocked_world()
    goods = world._cultivators.resources
    home, lot = (4, 3), (4, 5)
    goods.claim(home, "village", goods.terrain, "", [])
    site = goods.sites[home]
    site.built = True
    site.house_plot = lot
    goods.stone[lot] = 0
    person_id, person = next(iter(goods.world.people.items()))
    person.y, person.x = lot
    job = ("build_house", lot, home)
    site.stock.update(wood=3)
    assert not goods.perform(person_id, person, job, None)
    site.stock.update(stone=1)
    assert goods.perform(person_id, person, job, None)[0]["type"] == "house_built"
    assert not goods.perform(person_id, person, job, None)
    assert goods.blocked[lot] and site.houses == [lot]
    assert goods.spent == {"wood": 3, "stone": 1} and not +site.stock


def test_paver_must_carry_warehouse_stone_to_the_plot():
    from god_model.core.roads import Roads

    goods = stocked_world()._cultivators.resources
    goods.roads = Roads()
    home, lot = (4, 3), (4, 5)
    goods.claim(home, "village", goods.terrain, "", [])
    site = goods.sites[home]
    key, person = next(iter(goods.world.people.items()))
    goods.stone[lot] = 0
    goods.roads.wear[lot] = 12
    site.stock["stone"] = 1
    goods.perform(key, person, ("load_paver", lot, home), None)
    assert goods.cargo[key] == ("stone", 1, 0, home)
    assert not site.stock["stone"] and not goods.blocked[lot]
    goods.drop_load(key, home)
    assert goods.piles[home]["stone"] == 1 and not goods.roads.shipments
    assert not goods.perform(key, person, ("pave", lot, home), None)


def test_settlers_build_both_kinds_and_conserve_materials():
    w = stocked_world()
    events = []
    for _ in range(120):
        events.extend(w.step()["events"])
    kinds = {e["type"] for e in events}
    assert {"sect_found", "village_found"} <= kinds
    deliveries = {
        (e["worker"], e["item"]) for e in events if e["type"] == "resource_delivery"
    }
    assert {t for _, t in deliveries} == {"food", "wood", "stone"}
    assert {s for s, _ in deliveries} == {"mortal", "cultivator"}


def test_dropped_food_can_be_salvaged_with_its_original_qi():
    world = stocked_world()
    group = world._cultivators
    goods = group.resources
    carrier, rescuer = list(group.people)[:2]
    person = group.people[rescuer]
    pos = person.y, person.x
    goods.claim(pos, "village", world.terrain, "commoner", [])
    goods.workplace[carrier] = pos
    world.qi[pos] -= 5
    goods.cargo[carrier] = "food", 3, 5, pos
    energy = world.total_energy
    assert goods.drop_load(carrier, pos)["amount"] == 3
    assert goods.workplace[carrier] == pos
    event, = goods.perform(rescuer, person, ("food", pos, pos), world.qi)
    assert event["from_pile"] and goods.cargo[rescuer] == ("food", 3, 5, pos)
    goods.perform(rescuer, person, ("deliver", pos, pos), world.qi)
    assert group.village_food[pos] == 3 and goods.sites[pos].food_qi == 5
    assert world.total_energy == energy


def test_no_stone_no_build_and_no_tree_on_a_reserved_site():
    world = stocked_world()
    resources = world._cultivators.resources
    resources.stone.fill(0)
    for _ in range(50):
        frame = world.step()
        assert not any(
            e["type"] in ("village_found", "sect_found") for e in frame["events"]
        )
        assert not (resources.blocked & (world._trees.ids != 0)).any()
    assert resources.sites


def test_partial_food_delivery_death_and_recovery_keep_food_and_qi():
    world = stocked_world()
    world.step()
    group = world._cultivators
    resources = group.resources
    home, site = next(iter(resources.sites.items()))
    key, p = next(iter(group.people.items()))
    resources.drop(key, home)
    food_limit = 8 * group.config.village_food_growth
    group.village_food[home] = food_limit - 1
    resources.cargo[key] = ("food", 3, 9, home)
    initial = world.total_energy
    (event,) = resources.perform(key, p, ("deliver", home, home), world.qi)
    assert event["amount"] == 1 and resources.piles[home]["food"] >= 2
    assert site.food_qi == 3 and resources.pile_qi[home] == 6
    resources.perform(key, p, ("food", home, home), world.qi)
    resources.drop(key, home)
    assert world.total_energy == initial and key not in resources.cargo


def test_raid_requires_actual_materials_and_one_builder():
    world = stocked_world()
    group = world._cultivators
    resources = group.resources
    for _ in range(100):
        world.step()
        if group.villages:
            break
    assert group.villages
    pos, site_id = next(iter(group.villages.items()))
    site = resources.sites[pos]
    site.stock.clear()
    group.civ.repair_at[site_id] = group.civ.time
    resources.advance(world.terrain, world.qi)
    assert site_id in group.civ.repair_at
    key, p = next(iter(group.people.items()))
    site.stock.update(wood=1, stone=1)
    (repaired,) = resources.perform(key, p, ("build", pos, pos), world.qi)
    assert repaired["type"] == "village_rebuild" and site_id not in group.civ.repair_at
    assert site.stock["wood"] == site.stock["stone"] == 0


def test_reserved_footprint_survives_reload_and_releases_after_flood():
    import pickle

    w = stocked_world()
    w.step()
    restored = pickle.loads(pickle.dumps(w))
    assert restored.step() == w.step()
    group = restored._cultivators
    pos, site = next(iter(group.resources.sites.items()))
    restored.terrain[pos] = 1
    group.resources.advance(restored.terrain, restored.qi)
    assert not group.resources.blocked[pos] and not group.resources.blocked[site.field]
    assert pos not in group.resources.sites


def test_granary_provisions_child_and_keeps_a_reserve():
    w = stocked_world()
    group = w._cultivators
    for _ in range(100):
        w.step()
        if group.villages:
            break
    pos = next(iter(group.villages))
    parents = [(k, p) for k, p in group.people.items() if p.realm is None][:2]
    for _, p in parents:
        p.y, p.x = pos
        p.age, p.satiety, p.wait = 21, 6, 0
    group.village_food[pos] = group.config.mortal_birth_energy + 6
    group.resources.sites[pos].food_qi = 14
    before = w.total_energy
    k, parent = parents[0]
    partner = group._birth_partner(k, parent)
    assert partner is not None
    (event,) = group._birth(k, parent, partner)
    assert group.village_food[pos] == 6
    assert group.people[event["id"]].satiety == group.config.mortal_birth_energy
    assert w.total_energy == before


def test_failed_harvest_does_not_create_grain_on_exhausted_field():
    w = stocked_world()
    w.step()
    r = w._cultivators.resources
    home, site = next(iter(r.sites.items()))
    w._trees.soil.fill(0)
    w._trees.subsoil.fill(0)
    key, p = next(iter(w._cultivators.people.items()))
    r.drop(key, home)
    before = r.food_in
    (event,) = r.perform(key, p, ("food", site.field, home), w.qi)
    assert event["amount"] == 0 and key not in r.cargo and r.food_in == before


def test_burn_consumes_food_then_residents_repair_the_damage():
    from god_model.core.utility import Choice

    w = stocked_world()
    g = w._cultivators
    for _ in range(80):
        w.step()
        if g.villages and g.sects:
            break
    pos, site_id = next(iter(g.villages.items()))
    # Direct one actual raid in this fixture, then leave subsequent turns autonomous.
    key, raider = next((k, p) for k, p in g.people.items() if p.realm is not None)
    old = (raider.y, raider.x)
    raider.y, raider.x = pos
    g.civ.act(
        g, w.qi, key, raider, Choice("village_burn", 1, target_id=site_id), w.utility
    )
    raider.y, raider.x = old
    assert site_id in g.civ.repair_at
    events = []
    for _ in range(50):
        events.extend(w.step()["events"])
        if site_id not in g.civ.repair_at:
            break
    assert any(
        e["type"] == "village_rebuild"
        and e["id"] == site_id
        and e["stone"] == 1
        and e["wood"] == 1
        for e in events
    )


def test_paid_upkeep_does_not_kill_worker_on_last_ration():
    world = stocked_world()
    group = world._cultivators
    key, p = next((k, p) for k, p in group.people.items() if p.realm is None)
    p.satiety = group.config.metabolism
    p.combat.hp = 1
    frame = world.step()
    assert key in group.people
    assert not any(e["type"] == "death" and e["id"] == key for e in frame["events"])


def test_granary_cannot_count_the_same_parent_twice():
    w = stocked_world()
    g = w._cultivators
    k, p = next((k, p) for k, p in g.people.items() if p.realm is None)
    w.step()
    pos, site = next(
        (q, s) for q, s in g.resources.sites.items() if s.kind == "village"
    )
    p.y, p.x = pos
    g.villages[pos] = site.id
    g.village_food[pos] = 30
    for other in g.people.values():
        other.wait = 10
    p.satiety, p.age, p.wait = 12, 30, 0
    assert g._birth_partner(k, p) is None


def test_nearby_depot_does_not_feed_a_distant_worker():
    w = stocked_world()
    w.step()
    g = w._cultivators
    pos = next(iter(g.resources.sites))
    key, p = next((k, p) for k, p in g.people.items() if p.realm is None)
    p.y, p.x = pos[0], pos[1] + 1
    p.satiety = 1
    g.village_food[pos] = 25
    frame = w.step()
    assert not any(
        e["type"] == "take_rations" and e["id"] == key for e in frame["events"]
    )


def test_cultivator_can_return_to_known_sect_from_a_distant_timber_trip():
    from god_model.core.utility import nearby_paths

    w = stocked_world()
    w.step()
    g = w._cultivators
    r = g.resources
    home = next(q for q, s in r.sites.items() if s.kind == "sect")
    key, p = next((k, p) for k, p in g.people.items() if p.realm is not None)
    p.y, p.x = 0, 0
    r.cargo[key] = ("wood", 3, 0, home)
    paths = nearby_paths(w.terrain, (0, 0))
    assert home not in nearby_paths(w.terrain, (0, 0), 10)
    choice, job = r.order(key, p, paths, dict.fromkeys(paths, 0))
    assert job == ("deliver", home, home)
    assert choice.step in ((0, 1), (1, 0))


def test_founder_can_survey_when_no_ridge_is_visible():
    from god_model.core.utility import nearby_paths

    w = stocked_world()
    g = w._cultivators
    key, p = next((k, p) for k, p in g.people.items() if p.realm is not None)
    p.y, p.x = 4, 3
    paths = nearby_paths(w.terrain, (p.y, p.x), 3)
    assert all(w.terrain[q] == 0 for q in paths)
    choices = list(g.civ.strategic_choices(g, key, p, paths, w.terrain))
    assert any(c.action == "survey_ridge" and c.step in paths for c in choices)


def test_hungry_worker_can_eat_a_real_harvest_on_the_field():
    world = stocked_world()
    world.step()
    group = world._cultivators
    resources = group.resources
    home, site = next((q, s) for q, s in resources.sites.items() if s.kind == "village")
    key, p = next((k, p) for k, p in group.people.items() if p.realm is None)
    pos = site.field
    p.y, p.x = pos
    p.satiety = 0
    world._trees.food.fill(0)
    for q in group.village_food:
        group.village_food[q] = 0
    before = int(world._trees.soil.sum())
    events = group._utility_mortal_turn(
        world.qi, world.terrain, world._trees, key, p, None, None, world.utility
    )
    (event,) = events
    assert event["type"] == "eat_field"
    assert p.satiety == event["amount"] == before - int(world._trees.soil.sum())


@pytest.mark.parametrize("built", [False, True])
def test_two_available_parents_meet_at_a_provisioned_village(built):
    world = stocked_world()
    world.step()
    g = world._cultivators
    home, site = next(
        (q, s) for q, s in g.resources.sites.items() if s.kind == "village"
    )
    site.built = built
    if built:
        g.villages[home] = site.id
    g.village_food[home] = 20
    (key, p), (_, mate) = [(k, p) for k, p in g.people.items() if p.realm is None][:2]
    for adult in g.people.values():
        adult.wait = 15
    for adult in (p, mate):
        adult.age, adult.wait, adult.satiety = 22, 0, 5
    p.y, p.x = site.field
    mate.y, mate.x = home
    g._utility_mortal_turn(
        world.qi, world.terrain, world._trees, key, p, None, None, world.utility
    )
    assert (p.y, p.x) == home and g.village_food[home] == 20
    (event,) = g._utility_mortal_turn(
        world.qi, world.terrain, world._trees, key, p, None, None, world.utility
    )
    assert event["type"] == "birth" and p.wait and mate.wait


def test_field_household_pays_from_two_adult_food_reserves():
    world = stocked_world()
    group = world._cultivators
    (key, first), (_, second) = list(group.people.items())[:2]
    for person in group.people.values():
        person.wait = 10
    for person in (first, second):
        person.y, person.x = 0, 0
        person.age, person.wait, person.satiety = 20, 0, 15
    second.x = 1
    assert group._birth_partner(key, first) is not None
    before = first.satiety + second.satiety
    (event,) = group._birth(key, first, second)
    child = group.people[event["id"]]
    assert child.satiety == before - first.satiety - second.satiety
    assert min(first.satiety, second.satiety) >= 4 * group.config.metabolism
    assert group._birth_partner(key, first) is None


def test_household_plots_only_use_clear_fertile_ground_near_the_field():
    w = stocked_world()
    w.step()
    resources = w._cultivators.resources
    site = next(s for s in resources.sites.values() if s.kind == "village")
    y, x = site.field
    neighbor = next(
        (r, c)
        for r in range(w.terrain.shape[0])
        for c in range(w.terrain.shape[1])
        if (r, c) != site.field and resources.can_tend((r, c), site)
    )
    assert abs(neighbor[0] - y) + abs(neighbor[1] - x) <= 3
    resources.blocked[neighbor] = True
    assert not resources.can_tend(neighbor, site)
    resources.blocked[neighbor] = False
    w._trees.soil[neighbor] = 0
    assert not resources.can_tend(neighbor, site)
    assert not resources.can_tend((0, 14), site)


def test_caregiver_can_awaken_after_finishing_childcare():
    from dataclasses import replace

    w = stocked_world()
    g = w._cultivators
    g.config = replace(g.config, awaken_per_million=1_000_000)
    key, p = next((k, p) for k, p in g.people.items() if p.realm is None)
    p.age, p.wait, p.satiety = 30, 10, 20
    w.step()
    assert key in g.people and p.realm is None
    p.wait, p.satiety = 0, 20
    w.step()
    assert p.realm == Realm.QI_REFINING

def test_worker_compares_loaded_leg_and_keeps_stone_during_detour():
    from collections import Counter
    from god_model.core.settlement_resources import Site
    from god_model.core.utility import nearby_paths

    world = stocked_world()
    group = world._cultivators
    r = group.resources
    home = (4, 4)
    r.sites = {home: Site(900, "village", (4, 3), "", 0, stock=Counter(wood=6))}
    group.village_food[home] = 100
    key, p = next((key,p) for key,p in group.people.items() if p.realm is None)
    p.y, p.x = 1, 5
    p.satiety = 25
    world.terrain[2:7,5] = 1
    near, efficient = (2, 6), (3, 4)
    r.stone.fill(0)
    r.stone[near] = r.stone[efficient] = 3

    def decide():
        paths = nearby_paths(world.terrain, (p.y,p.x))
        return r.order(key, p, paths, {})

    _, job = decide()
    assert job == ("stone", efficient, home)
    p.y, p.x = efficient
    r.perform(key, p, job, world.qi)
    for cell in ((3,4),(4,3),(5,4),(4,5)):
        world.terrain[cell] = 1
    p.y, p.x = 3, 3
    assert decide() is None
    assert r.cargo[key][:2] == ("stone", 3)
    world.terrain[4,3] = 0
    choice, job = decide()
    assert choice.step == (4,3) and job == ("deliver", home, home)
    p.y, p.x = home
    r.perform(key,p,job,world.qi)
    assert key not in r.cargo and r.sites[home].stock["stone"] == r.extracted["stone"] == 3
