from god_model.core import GridCore, HerbivoreRules, TerrainRules
from god_model.core.cultivators import CultivatorConfig
from god_model.core.cultivation import Realm
from god_model.core.trees import TreeRules
import pytest


@pytest.mark.parametrize("local,expected", [(0, None), (156, True), (240, True)])
@pytest.mark.parametrize("remains", [False, True])
def test_natural_trial_balances_atmosphere_body_and_remains(local, expected, remains):
    # The cultivator begins with 41 qi and releases one in upkeep before attempting.
    core = GridCore([[0]], [[41 + local]], seed=3, rules=TerrainRules(remains_enabled=remains),
                    cultivators=CultivatorConfig(initial_mortals=((0, 0, 41),),
                                                 breakthrough_trials=True, gather_range=3, stabilization_ticks=1,
                                                 trial_percent=100, demonic_trial_percent=100))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.QI_REFINING)
    frame = core.step()
    assert frame["entities"][0]["realm"] == "foundation"
    assert frame["entities"][0]["storm_gathering"]
    assert not any(e["type"] == "breakthrough_trial" for e in frame["events"])
    frame = core.step()
    history = [frame]
    while key in people.active_trials:
        cloud = people.active_trials[key]
        assert core.qi.item() + person.energy + cloud["remaining"] == 41 + local
        history.append(core.step())
    logged = [event for record in history for event in record["events"]]
    trials = [e for e in logged if e["type"] == "breakthrough_trial"]
    bolts = [e for e in logged if e["type"] == "trial_bolt"]
    charge = (local + 2) // 4
    if expected is None:
        assert not trials and not bolts
    else:
        assert trials[0]["survived"] is expected and 0 < trials[0]["strike"] <= charge
        assert [e["wave"] for e in bolts] == [1, 2, 3]
        counters = [e for e in logged if e["type"] == "trial_counter"]
        assert sum(e["bolt"] for e in bolts) + sum(e["amount"] for e in counters) == trials[0]["strike"] + trials[0]["cloud_drawn"]
        assert len([e for e in logged if e["type"] == "trial_breath"]) + len(counters) == 2
    if expected is False:
        assert not history[-1]["entities"]
        if remains:
            assert core.remains.total_energy > 0
    else:
        assert person.realm == Realm.FOUNDATION
    assert core.total_energy == 41 + local
    assert frame["action"]["type"] == "none"


def world(energy):
    return GridCore(
        [[0, 0]], [[150, 150]], seed=42,
        rules=TerrainRules(decision_interval=1),
        cultivators=CultivatorConfig(initial_mortals=((0, 0, energy),),
                                    awaken_per_million=1_000_000),
    )


def test_same_roll_can_summon_a_storm_for_only_the_demonic_ascendant():
    class Roll:
        def integers(self, maximum):
            assert maximum == 100
            return 45

    core = GridCore([[0, 0]], [[90, 90]], seed=4, cultivators=CultivatorConfig(
        initial_mortals=((0, 0, 45), (1, 0, 45)), breakthrough_trials=True,
        civilization_enabled=True, stabilization_ticks=3))
    people = core._cultivators
    for key, person in people.people.items():
        people._promote(person, Realm.QI_REFINING)
        people._attempt_breakthrough(key, person, Realm.FOUNDATION, Roll())
    records = {e["faction"]: e for e in people.entities()}
    assert records["demonic"]["storm_gathering"] and not records["righteous"]["storm_gathering"]
    assert all(e["realm"] == "foundation" and e["stabilization_left"] == 3 for e in records.values())


@pytest.mark.parametrize("size,reserve,charge,survived",
                         [(1, 42, 50, True), (7, 42, 50, False),
                          (1, 50, 42, True), (7, 50, 42, False)])
def test_contested_uptake_can_reverse_either_initial_advantage(size, reserve, charge, survived):
    middle = size // 2
    # On a single cell both gathers see the innermost donor. The larger map also
    # exposes a rich outer ring to the cloud, with exactly the same opening charge.
    qi = [[200] * size for _ in range(size)]
    qi[middle][middle] += reserve
    core = GridCore([[0]*size for _ in range(size)], qi, seed=5, cultivators=CultivatorConfig(
        initial_mortals=((middle, middle, reserve),), breakthrough_trials=True, gather_range=3))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.FOUNDATION)
    core.qi[middle,middle] -= charge
    people.active_trials[key] = dict(remaining=charge, total=charge, reserve=reserve,
                                     waves=3, sent=0, next_bolt=person.age+6)
    budget = core.total_energy
    events = []
    for _ in range(12):
        events.extend(core.step()["events"])
        assert core.total_energy == budget and core.qi.min() >= 0
    result, = [e for e in events if e["type"] == "breakthrough_trial"]
    assert (result["reserve"], result["strike"], result["survived"]) == (reserve, charge, survived)
    assert any(e["type"] == "trial_draw" and e["body_gain"] and e["cloud_gain"] for e in events)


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


def test_mana_only_cultivator_survives_a_depleted_reserve_and_absorbs_qi():
    core = GridCore(
        [[0]], [[1]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 1),), awaken_per_million=1_000_000,
            cultivator_mana_only=True,
        ),
    )
    target = core.step()["entities"][0]
    for _ in range(3):
        frame = core.step()
        assert frame["entities"][0]["id"] == target["id"]
        assert frame["entities"][0]["state"] == "cultivate"
        assert frame["entities"][0]["energy"] == 1
        assert core.total_energy == 1


def test_cultivator_dies_after_consecutive_empty_mana_ticks_and_recovery_resets_timer():
    core = GridCore(
        [[0]], [[2]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 1), (0, 0, 1)), cultivator_mana_only=True,
            cultivator_mana_grace_ticks=2,
        ),
    )
    cultivators = core._cultivators
    (target_id, target), (_, donor) = list(cultivators.people.items())
    cultivators._promote(target, Realm.QI_REFINING)
    target.energy, donor.energy = 0, 2
    assert core.step()["entities"][0]["mana_empty_ticks"] == 1

    donor.energy -= 1
    core.qi[0, 0] += 1
    assert core.step()["entities"][0]["mana_empty_ticks"] == 0

    donor.energy += target.energy
    target.energy = 0
    assert core.step()["entities"][0]["mana_empty_ticks"] == 1
    frame = core.step()
    assert any(event.get("id") == target_id and event.get("cause") == "mana_depletion"
               for event in frame["events"])
    assert all(entity["id"] != target_id for entity in frame["entities"])
    assert core.total_energy == 2


def test_tribulation_kills_target_and_releases_its_energy_plus_the_strike():
    action = {"type": "tribulation", "region": [0, 0, 2, 1]}
    for energy in (20, 45):
        core = world(energy)
        target = core.step()["entities"][0]
        tick = core.step(action)
        outcome = next(event for event in tick["events"] if event["type"] == "tribulation_result")
        assert outcome["target_id"] == target["id"]
        assert outcome["survived"] is False
        assert not tick["entities"]
        burst = next(event for event in tick["events"] if event["type"] == "energy_burst")
        assert burst["amount"] == target["energy"] + core._cultivators.config.strike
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


def test_food_only_mortal_starves_with_qi_when_no_food_exists():
    core = GridCore(
        [[0]], [[150]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 4),), mortal_ecology=True, mortal_food_only=True,
        ),
    )
    # The final full ration still covers that turn. Starvation starts one tick later.
    for _ in range(13):
        frame = core.step()
        assert frame["entities"][0]["energy"] == 4
    assert frame["entities"][0]["satiety"] == 0
    frame = core.step()
    assert frame["entities"] == []
    assert any(event.get("cause") == "starvation" for event in frame["events"])
    assert core.total_energy == 150


def test_mortal_can_passively_recover_one_mana_without_refilling_satiety():
    core = GridCore(
        [[0]], [[4]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 4),), mortal_ecology=True, mortal_food_only=True,
            mortal_passive_mana=True, mortal_mana_grace_ticks=2,
        ),
    )
    person = next(core._cultivators.people.values())
    person.energy = 0
    core.qi[0, 0] = 4
    for expected_satiety in (3, 2):
        entity = core.step()["entities"][0]
        assert (entity["energy"], entity["satiety"], entity["mana_empty_ticks"]) == (1, expected_satiety, 0)
        assert core.qi.item() == 3
        assert core.total_energy == 4


def test_food_only_mortals_can_breed_before_they_are_full():
    core = GridCore(
        [[0]], [[150]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 18),) * 3, mortal_ecology=True, mortal_food_only=True,
            mortal_birth_satiety=16,
        ),
    )
    for person in core._cultivators.people.values():
        core.qi[0, 0] += person.energy
        person.energy = 0
    frame = core.step()
    newborn_id = next(event["id"] for event in frame["events"] if event["type"] == "birth")
    newborn = next(entity for entity in frame["entities"] if entity["id"] == newborn_id)
    assert (newborn["energy"], newborn["satiety"]) == (0, 8)
    assert core.total_energy == 150


def test_harvest_feeds_a_mortal_without_draining_the_tree_or_mortal_qi():
    core = GridCore(
        [[0]], [[150]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules(initial=((0, 0, 12),), capacity=12, uptake=1),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 4),), mortal_ecology=True, mortal_food_only=True,
        ),
    )
    entities = {entity["kind"]: entity for entity in core.step()["entities"]}
    assert (entities["mortal"]["energy"], entities["mortal"]["satiety"]) == (4, 5)
    assert (entities["tree"]["energy"], entities["tree"]["food"]) == (12, 10)
    assert core.total_energy == 150


def test_starving_mortal_can_walk_to_food_while_it_has_hp_left():
    core = GridCore(
        [[0, 0]], [[150, 150]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules(initial=((1, 0, 12),), capacity=12, uptake=1),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 1),), mortal_ecology=True, mortal_food_only=True,
        ),
    )
    first = next(e for e in core.step()["entities"] if e["kind"] == "mortal")
    second = next(e for e in core.step()["entities"] if e["kind"] == "mortal")
    assert (first["x"], first["satiety"]) == (1, 0)
    assert second["satiety"] > 0
    assert core.total_energy == 300


def test_hungry_mortal_can_hunt_with_zero_mana_and_no_mana_loot():
    core = GridCore(
        [[0]], [[150]], seed=42,
        rules=TerrainRules(utility_ai_enabled=True),
        trees=TreeRules(initial=(), capacity=12, uptake=1),
        herbivores=HerbivoreRules(initial=((0, 0, 2),), max_hp=1),
        cultivators=CultivatorConfig(
            initial_mortals=((0, 0, 4),), mortal_ecology=True, mortal_food_only=True,
        ),
    )
    person = next(core._cultivators.people.values())
    core.qi[0, 0] += person.energy
    person.energy = 0
    frame = core.step()
    assert any(event["type"] == "kill" and event["absorbed"] == 0 for event in frame["events"])
    mortal = next(entity for entity in frame["entities"] if entity["kind"] == "mortal")
    assert (mortal["energy"], mortal["satiety"]) == (0, 5)
    assert core.total_energy == 150


def test_regional_gather_competes_for_real_donors_at_map_corner():
    import numpy as np
    from god_model.core.cultivators import _gather_qi

    qi = np.array([[0, 2, 4, 80], [1, 3, 80, 80], [2, 80, 80, 80]])
    original = qi.copy()
    first = _gather_qi(qi, (0, 0), 3, 7, 1)
    second = _gather_qi(qi, (0, 0), 3, 7, 2)
    assert (first, second) == (7, 5)
    assert np.all(qi >= 0) and np.all(qi[original == 80] == 80)
    assert qi.sum() + first + second == original.sum()


def test_regional_cultivation_uses_neighbours_in_both_decision_modes():
    import numpy as np

    for utility in (False, True):
        core = GridCore([[0]*5 for _ in range(5)], [[10]*5 for _ in range(5)], seed=42,
                        rules=TerrainRules(utility_ai_enabled=utility),
                        cultivators=CultivatorConfig(initial_mortals=((2, 2, 1),),
                                                     gather_range=3, cultivator_mana_only=True))
        group = core._cultivators
        person = next(iter(group.people.values()))
        group._promote(person, Realm.QI_REFINING)
        core.qi[2, 2] = 0
        before = core.qi.copy()
        total = core.total_energy
        group.tick(core.qi, core.terrain, core.event_rng, utility=core.utility)
        assert person.state == "cultivate" and person.energy > 1
        assert np.count_nonzero(before > core.qi) >= 2
        assert core.total_energy == total

def test_smoothing_moves_through_the_ambient_field_and_contests_ordinary_uptake():
    from collections import Counter

    core = GridCore([[0]*7], [[360, 0, 0, 64, 0, 0, 0]], seed=1,
                    cultivators=CultivatorConfig(initial_mortals=((3, 0, 64),), gather_range=1))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.FOUNDATION)
    # Move an existing reserve into the trial to keep the world's initial budget.
    person.energy -= 3
    people.active_trials[key] = dict(total=3, remaining=3, waves=3, sent=0, next_bolt=7, reserve=61)
    totals = Counter()
    for tick in range(7):
        frame = core.step(dict(type="smooth_qi",region=[0,0,7,1]) if tick == 0 else None)
        assert frame["total_energy"] == 424
        for flow in (e for e in frame["events"] if e["type"] == "qi_transport"):
            for seg in flow["routes"]:
                assert max(abs(a-b) for a,b in zip(seg["source"],seg["dest"])) == 1
            for name in ("qi_sent","qi_landed","qi_to_body","qi_to_storm","qi_dispersed"):
                totals[name] += flow[name]
            assert totals["qi_sent"] == sum(totals[k] for k in totals if k != "qi_sent") + flow["qi_in_transit"]
        if tick == 0:
            assert core.qi[0,1] > core.qi[0,6]
            assert all(seg["dest"][0] <= 1 for seg in flow["routes"])
    assert totals["qi_to_body"] > 0 and totals["qi_to_storm"] > 0
    assert not core._currents


@pytest.mark.parametrize("distance,expected", [(0, (3, 1)), (1, (2, 2)), (2, (1, 3)), (3, (0, 4))])
def test_storm_and_body_draw_ambient_qi_with_the_same_mirrored_weights(distance, expected):
    core = GridCore([[0]*4], [[6, 0, 0, 0]], seed=1,
                    cultivators=CultivatorConfig(initial_mortals=((0, 0, 6),), gather_range=3))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.FOUNDATION)
    core.qi[0, distance] = 75
    people.active_trials[key] = dict(total=3, remaining=3, waves=3, sent=0, next_bolt=0, reserve=6)
    before = core.total_energy
    exchange = people._weather_trial(core.qi, key, person)[0]
    assert (exchange["body_gain"], exchange["cloud_gain"]) == expected
    assert core.total_energy == before


@pytest.mark.parametrize("age", [2, 5])
def test_disputed_last_unit_has_no_fixed_first_collector(age):
    core = GridCore([[0]], [[11]], seed=1,
                    cultivators=CultivatorConfig(initial_mortals=((0, 0, 10),), gather_range=3))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.FOUNDATION)
    person.age = age
    person.energy -= 3
    people.active_trials[key] = dict(total=3, remaining=3, waves=3, sent=0, next_bolt=0, reserve=7)
    exchange = people._weather_trial(core.qi, key, person)[0]
    expect_body = int((age+key) % 4 < 3)
    assert (exchange["body_gain"], exchange["cloud_gain"]) == (expect_body, 1-expect_body)
    assert core.total_energy == 11


@pytest.mark.parametrize("density", [100, 10000])
def test_intake_caps_apply_during_cloud_formation_as_well_as_bolts(density):
    from god_model.core.cultivators import STORM_INTAKE, WARD_INTAKE

    core = GridCore([[0]*7 for _ in range(7)], [[density]*7 for _ in range(7)], seed=9,
                    cultivators=CultivatorConfig(initial_mortals=((3,3,20),), gather_range=3))
    people = core._cultivators
    key, person = next(iter(people.people.items()))
    people._promote(person, Realm.FOUNDATION)
    before = core.total_energy
    events = people._resolve_breakthrough_trial(core.qi, key, person)
    for _ in range(2):
        draw, = [e for e in events if e["type"] == "trial_draw"]
        assert (draw["body_gain"], draw["cloud_gain"]) == (WARD_INTAKE, STORM_INTAKE)
        assert core.total_energy == before
        person.age += 1
        events = people._weather_trial(core.qi, key, person)
