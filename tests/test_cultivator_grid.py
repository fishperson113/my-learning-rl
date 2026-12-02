from god_model.core import GridCore, HerbivoreRules, TerrainRules
from god_model.core.cultivators import CultivatorConfig
from god_model.core.cultivation import Realm
from god_model.core.trees import TreeRules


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
    for _ in range(12):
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
