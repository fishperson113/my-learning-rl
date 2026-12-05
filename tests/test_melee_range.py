from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, PredatorRules, TerrainRules, TreeRules


def test_predator_can_strike_adjacent_prey_before_it_flees():
    core = GridCore([[0, 0]], [[80, 80]], seed=42, rules=TerrainRules(melee_range=1),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules(((0, 0, 20),), max_hp=4),
                    predators=PredatorRules(((1, 0, 30),)))
    record = core.step()
    assert [e["type"] for e in record["events"]] == ["attack", "kill", "death"]
    contact = record["events"][0]
    assert (contact["attacker_x"], contact["target_x"], contact["damage"]) == (1, 0, 4)
    assert contact["counter_damage"] == record["entities"][0]["max_hp"] - record["entities"][0]["hp"]
    assert record["entities"][0]["kind"] == "predator"
    assert record["entities"][0]["x"] == 1
    assert record["entities"][0]["hp"] < record["entities"][0]["max_hp"]
    assert core.total_energy == 160
    assert core.header()["env_spec"]["env_version"] == "1.1.0"


def test_diagonal_prey_is_out_of_reach_for_this_tick():
    core = GridCore([[0, 0], [0, 0]], [[80, 80], [80, 80]], seed=42, rules=TerrainRules(melee_range=1),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules(((0, 0, 20),)),
                    predators=PredatorRules(((1, 1, 30),)))
    assert not any(event["type"] == "attack" for event in core.step()["events"])
    assert core.total_energy == 320


def test_cultivators_duel_across_adjacent_vein_cells():
    core = GridCore([[3, 3]], [[100, 100]], seed=42, rules=TerrainRules(melee_range=1, vein_low=0),
                    cultivators=CultivatorConfig(initial_mortals=((0, 0, 20), (1, 0, 20)),
                                                awaken_per_million=1_000_000))
    core.step()
    record = core.step()
    assert sum(e["type"] == "attack" for e in record["events"]) == 1
    assert all(e["hp"] < e["max_hp"] for e in record["entities"])
    assert core.total_energy == 200


def test_mortal_can_hunt_adjacent_herbivore():
    core = GridCore([[0, 0]], [[80, 80]], seed=42, rules=TerrainRules(melee_range=1),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules(((0, 0, 20),), max_hp=4),
                    cultivators=CultivatorConfig(initial_mortals=((1, 0, 15),), mortal_ecology=True))
    record = core.step()
    assert any(e["type"] == "kill" for e in record["events"])
    contact = next(e for e in record["events"] if e["type"] == "attack")
    assert contact["attacker_id"] == record["entities"][0]["id"]
    assert (contact["attacker_x"], contact["target_x"], contact["damage"]) == (1, 0, 4)
    assert [entity["kind"] for entity in record["entities"]] == ["mortal"]
    assert core.total_energy == 160


def test_predator_cannot_strike_and_parent_in_the_same_tick():
    core = GridCore([[0, 0, 0]], [[80, 80, 80]], seed=42, rules=TerrainRules(melee_range=1),
                    trees=TreeRules((), 1, 10), herbivores=HerbivoreRules(((0, 0, 20),), max_hp=4),
                    predators=PredatorRules(((1, 0, 30), (2, 0, 30)), adulthood=1))
    record = core.step()
    assert any(event["type"] == "attack" for event in record["events"])
    assert not any(event["type"] == "birth" for event in record["events"])
    assert core.total_energy == 240
