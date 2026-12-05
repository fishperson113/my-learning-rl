import numpy as np

from god_model.core.cultivators import CultivatorConfig, Cultivators
from god_model.core.cultivation import Realm
from god_model.core.herbivores import HerbivoreRules, Herbivores
from god_model.core.predators import PredatorRules, Predators
from god_model.core.remains import Remains
from god_model.core.trees import Trees, TreeRules
from god_model.core.utility import UtilityAI


def test_hungry_wolf_searches_beyond_empty_home_and_stops_to_eat():
    terrain = np.zeros((1, 19), dtype=int)
    qi = np.full_like(terrain, 20)
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(()), ids)
    wolves = Predators(qi, terrain, PredatorRules(((0, 0, 10),), food_limited=True), ids)
    remains = wolves.remains = Remains(qi.shape)
    remains.deposit("herbivore", 0, 16, 0, 9)
    utility = UtilityAI(21)
    wolf = next(wolves.population.values())
    for _ in range(18):
        wolves.tick(qi, terrain, (deer, None), None, utility=utility)
        if wolf.state == "scavenge":
            break
    assert wolf.x == 16 and wolf.satiety > 0
    assert remains.available("meat", 0, 16) < 9
    assert qi.sum() + wolf.energy + remains.total_energy == 19 * 20


def test_fed_wolf_returns_toward_its_last_meal_instead_of_founder_position():
    terrain = np.zeros((1, 11), dtype=int)
    qi = np.full_like(terrain, 20)
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(()), ids)
    wolves = Predators(qi, terrain, PredatorRules(((0, 0, 10),), food_limited=True), ids)
    wolf = next(wolves.population.values())
    wolf.x = 10
    remains = wolves.remains = Remains(qi.shape)
    remains.deposit("herbivore", 0, 10, 0, 3)
    utility = UtilityAI(3)
    wolves.tick(qi, terrain, (deer, None), None, utility=utility)
    assert wolf.state == "scavenge"
    wolf.x = 6
    wolves.tick(qi, terrain, (deer, None), None, utility=utility)
    assert wolf.x == 7


def test_a_crowded_feeding_patch_needs_a_surplus_before_breeding():
    terrain = np.zeros((1, 12), dtype=int)
    qi = np.full_like(terrain, 40)
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(()), ids)
    rules = PredatorRules(tuple((x, 0, 20) for x in (0, 1, 8, 9)), food_limited=True)
    wolves = Predators(qi, terrain, rules, ids)
    wolves.remains = Remains(qi.shape)
    for wolf in wolves.population.values():
        wolf.age = rules.adulthood
        wolf.satiety = wolves.breeding_food
    parent = next(wolves.population.values())
    wolves._utility_food((deer, None))
    assert wolves._ready(parent)
    for wolf in wolves.population.values():
        wolf.x = 0
    wolves._utility_food((deer, None))
    assert not wolves._ready(parent)
    parent.satiety = rules.bite * 2
    assert wolves._ready(parent)
    parent.satiety = wolves.breeding_food
    wolves.remains.deposit("herbivore", 0, 0, 0, rules.bite)
    assert wolves._ready(parent)


def test_deer_walks_to_fallen_forage_and_leaves_the_wood():
    terrain = np.zeros((1, 2), dtype=int)
    qi = np.array([[12, 0]])
    ids = iter(range(1, 10)).__next__
    trees = Trees(qi, terrain, TreeRules((), 1, 10), ids)
    deer = Herbivores(qi, terrain, HerbivoreRules(((0, 0, 12),), bite=3), ids)
    pool = deer.remains = Remains(qi.shape)
    pool.deposit("tree", 0, 1, 8, 10, forage=2)
    utility = UtilityAI(3)
    for _ in range(2):
        deer.tick(qi, terrain, trees, None, utility=utility)
    grazer = next(deer.population.values())
    assert (grazer.x, grazer.satiety, grazer.state) == (1, 2, "scavenge")
    assert pool.available("forage", 0, 1) == 0
    assert pool.available("wood", 0, 1) > 0
    deer.tick(qi, terrain, trees, None, utility=utility)
    assert (grazer.satiety, grazer.state) == (1, "idle")
    assert int(qi.sum()) + grazer.energy + pool.total_energy == 20


def test_wolf_walks_to_starved_deer_and_food_pays_future_upkeep():
    terrain = np.zeros((1, 3), dtype=int)
    qi = np.array([[9, 0, 1]])
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(((2, 0, 1),)), ids)
    wolves = Predators(qi, terrain, PredatorRules(((0, 0, 9),), bite=2), ids)
    pool = deer.remains = wolves.remains = Remains(qi.shape)
    deer.upkeep(qi)
    initial = pool.available("meat", 0, 2)
    assert initial > 2
    utility = UtilityAI(3)
    for _ in range(3):
        wolves.tick(qi, terrain, (deer, None), None, utility=utility)
    wolf = next(wolves.population.values())
    assert (wolf.x, wolf.state, wolf.satiety, wolf.energy) == (2, "scavenge", 2, 6)
    assert pool.available("meat", 0, 2) == initial - 2
    wolves.upkeep(qi)
    assert (wolf.satiety, wolf.energy) == (1, 6)
    assert int(qi.sum()) + wolf.energy == 10


def test_hunt_preserves_spent_mana_and_mortal_eats_a_finite_bite():
    terrain = np.zeros((1, 2), dtype=int)
    qi = np.array([[11, 5]])
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(((0, 0, 11),), max_hp=3), ids)
    people = Cultivators(qi, terrain, CultivatorConfig(
        initial_mortals=((1, 0, 5),), mortal_ecology=True, mortal_food_only=True,
    ), ids)
    pool = deer.remains = people.remains = Remains(qi.shape)
    person = people.people[2]
    person.x = 0
    people.fight_animal(qi, 2, person, 1, deer)
    assert int(qi.sum()) == 8
    assert person.energy == 4
    initial = pool.available("meat", 0, 0)
    assert initial > 2
    person.satiety = 0
    people._utility_mortal_turn(qi, terrain, None, 2, person, deer, None, UtilityAI(3))
    assert person.satiety == 2
    assert pool.available("meat", 0, 0) == initial - 2
    _, remaining_qi = pool.take("meat", 0, 0, initial)
    assert int(qi.sum()) + person.energy + remaining_qi == 16


def test_mutual_kill_deposits_both_animals_at_their_own_cells():
    terrain = np.zeros((1, 2), dtype=int)
    qi = np.array([[9, 11]])
    ids = iter(range(1, 10)).__next__
    deer = Herbivores(qi, terrain, HerbivoreRules(((0, 0, 9),), max_hp=1), ids)
    wolves = Predators(qi, terrain, PredatorRules(((1, 0, 11),), max_hp=1), ids)
    pool = deer.remains = wolves.remains = Remains(qi.shape)
    wolves.melee_range = 1
    wolves.strike_before_flee(qi, deer)
    assert not deer.population and not wolves.population
    assert qi.tolist() == [[2, 2]]
    assert pool.take("meat", 0, 0, 5) == (1, 7)
    assert pool.take("meat", 0, 1, 5) == (1, 9)


def test_flood_and_tribulation_leave_human_bodies_and_release_lightning():
    terrain = np.zeros((1, 2), dtype=int)
    qi = np.array([[14, 25]])
    ids = iter(range(1, 10)).__next__
    people = Cultivators(qi, terrain, CultivatorConfig(
        initial_mortals=((0, 0, 14), (1, 0, 10)), strike=12,
    ), ids)
    pool = people.remains = Remains(qi.shape)
    terrain[0, 0] = 1
    people.flood(qi, terrain)
    people._promote(people.people[2], Realm.QI_REFINING)
    people.tribulation(qi, (1, 0, 1, 1))
    assert not people.people
    assert pool.take("body", 0, 0, 100) == (10, 14)
    assert pool.take("body", 0, 1, 100) == (20, 10)
    assert int(qi.sum()) == 15
