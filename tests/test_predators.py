from god_model.core import GridCore, HerbivoreRules, PredatorRules, TreeRules


def test_predator_and_herbivore_exchange_damage_and_conserve_qi():
    core = GridCore(
        [[0]], [[300]], seed=42,
        trees=TreeRules((), 1, 10),
        herbivores=HerbivoreRules(((0, 0, 20),), max_hp=4),
        predators=PredatorRules(((0, 0, 30),)),
    )
    tick = core.step()
    assert any(event["type"] == "attack" for event in tick["events"])
    assert any(event["type"] == "kill" for event in tick["events"])
    assert [entity["kind"] for entity in tick["entities"]] == ["predator"]
    assert tick["entities"][0]["hp"] < tick["entities"][0]["max_hp"]
    assert core.total_energy == 300


def test_herbivore_flees_when_there_is_a_dry_escape_route():
    core = GridCore(
        [[0, 0]], [[100, 100]], seed=42, trees=TreeRules((), 1, 10),
        herbivores=HerbivoreRules(((0, 0, 20),)),
        predators=PredatorRules(((0, 0, 30),)),
    )
    tick = core.step()
    herbivore = next(entity for entity in tick["entities"] if entity["kind"] == "herbivore")
    assert (herbivore["x"], herbivore["state"]) == (1, "flee")
    assert core.total_energy == 200
