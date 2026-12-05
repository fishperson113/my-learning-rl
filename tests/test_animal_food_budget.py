import numpy as np

from god_model.core.herbivores import HerbivoreRules, Herbivores
from god_model.core.predators import PredatorRules, Predators
from god_model.core.remains import Remains
from god_model.core.trees import TreeRules, Trees
from god_model.core.utility import UtilityAI


def test_founder_food_comes_from_trees_and_wolves_arrive_empty():
    land = np.zeros((1, 1), dtype=int)
    qi = np.array([[100]])
    ids = iter(range(1, 20)).__next__
    trees = Trees(qi, land, TreeRules(((0, 0, 15),), 2, 20, food_capacity=14), ids)
    deer = Herbivores(qi, land, HerbivoreRules(((0, 0, 12),), food_limited=True), ids)
    wolves = Predators(qi, land, PredatorRules(((0, 0, 12),), food_limited=True), ids)
    deer.establish_founders(trees)
    wolves.establish_founders(trees)
    assert int(trees.food[0, 0]) == 4
    assert deer.population[2].satiety + deer.tissue[2] == 10
    assert wolves.population[3].satiety == 0 and not wolves.tissue


def test_wolf_spreads_one_meat_ration_over_three_ticks():
    land = np.zeros((1, 1), dtype=int)
    qi = np.array([[10]])
    wolves = Predators(qi, land, PredatorRules(((0, 0, 10),), food_limited=True),
                       iter(range(1, 20)).__next__)
    wolf = wolves.population[1]
    wolf.satiety = 2
    for _ in range(6):
        wolves.upkeep(qi)
    assert (wolf.satiety, wolf.energy, wolf.age) == (0, 10, 6)
    for _ in range(3):
        wolves.upkeep(qi)
    assert wolf.energy == 10 and int(qi.sum()) == 0
    assert wolf.combat.hp == wolf.combat.max_hp - 1


def test_grazing_uses_standing_food_and_builds_finite_edible_tissue():
    land = np.zeros((1, 2), dtype=int)
    qi = np.array([[50, 50]])
    ids = iter(range(1, 20)).__next__
    trees = Trees(qi, land, TreeRules(((0, 0, 12),), 2, 20, food_capacity=10), ids)
    deer = Herbivores(qi, land, HerbivoreRules(((0, 0, 12), (1, 0, 12)), food_limited=True), ids)
    deer.remains = Remains(qi.shape)
    deer._death(3, qi, "combat")
    assert deer.remains.available("meat", 0, 1) == 0
    animal = deer.population[2]
    deer._feed(qi, 2, animal, trees, trees.food)
    assert (int(trees.energy[0, 0]), int(trees.food[0, 0])) == (12, 7)
    deer._death(2, qi, "combat")
    assert deer.remains.available("meat", 0, 0) == 3
    assert deer.remains.total_energy + int(qi.sum()) + int(trees.energy.sum()) == 100


def test_reproduction_costs_food_and_mates_can_reach_each_other():
    land = np.zeros((1, 4), dtype=int)
    qi = np.full((1, 4), 40)
    ids = iter(range(1, 20)).__next__
    trees = Trees(qi, land, TreeRules((), 1, 20, food_capacity=10), ids)
    deer = Herbivores(qi, land, HerbivoreRules(((0, 0, 22), (3, 0, 22)),
        adulthood=2, birth_threshold=15, bite=3, food_limited=True), ids)
    for animal in deer.population.values():
        animal.age = 5
        assert not deer._ready(animal)
        animal.satiety = 8
        assert deer._ready(animal)
    utility = UtilityAI(2)
    for _ in range(2):
        deer.tick(qi, land, trees, None, prepared=True, utility=utility)
    assert len(deer.population) == 3
    assert sum(a.satiety for a in deer.population.values()) < 16


def test_wolf_feeds_from_actual_prey_and_recovers_from_retaliation():
    land = np.zeros((1, 1), dtype=int)
    qi = np.array([[80]])
    ids = iter(range(1, 20)).__next__
    deer = Herbivores(qi, land, HerbivoreRules(((0, 0, 20),), max_hp=2, food_limited=True), ids)
    wolves = Predators(qi, land, PredatorRules(((0, 0, 15),), bite=4, food_limited=True), ids)
    pool = deer.remains = wolves.remains = Remains(qi.shape)
    deer.population[1].satiety = 7
    wolf = wolves.population[2]
    wolves._fight_herbivore(qi, 2, wolf, deer, 1, deer.population[1])
    assert pool.available("meat", 0, 0) == 3
    assert wolf.satiety > 0
    assert wolf.combat.hp == wolves.rules.max_hp - 2
    assert int(qi.sum()) + wolf.energy + pool.total_energy == 80


def test_cold_uses_food_before_health_and_tree_cover_avoids_extra_cost():
    from god_model.core.weather import ValleyWeather
    land = np.zeros((1, 2), dtype=int)
    qi = np.full((1, 2), 40)
    herd = Herbivores(qi, land, HerbivoreRules(((0,0,8),(1,0,8)), food_limited=True,
                       adulthood=30, lifespan=200), iter(range(1,5)).__next__)
    herd.weather = ValleyWeather(land.shape, 2)
    herd.weather.temperature = -8
    herd.canopy_ids = np.array([[0,7]])
    for animal in herd.population.values():
        animal.satiety = 15
    for _ in range(6):
        herd.upkeep(qi)
    outside, covered = herd.population[1], herd.population[2]
    assert outside.satiety == covered.satiety - 2
    assert outside.combat.hp == covered.combat.hp
    outside.satiety = covered.satiety = 0
    for _ in range(3):
        herd.upkeep(qi)
    assert outside.combat.hp < covered.combat.hp


def test_seasonal_breeding_and_autumn_reserve_require_real_food():
    from god_model.core.weather import ValleyWeather
    land = np.zeros((1, 1), dtype=int)
    qi = np.array([[80]])
    ids = iter(range(1, 20)).__next__
    rules = PredatorRules(((0,0,20),), birth_threshold=15,bite=4,food_limited=True)
    wolves = Predators(qi, land, rules, ids)
    wolf = wolves.population[1]
    wolf.age = rules.adulthood
    sky = wolves.weather = ValleyWeather(land.shape, 2)
    wolf.satiety = wolves.breeding_food
    assert wolves._ready(wolf)
    sky.season = "winter"
    assert not wolves._ready(wolf)
    wolf.satiety += 2
    assert wolves._ready(wolf)
    herd = Herbivores(qi, land, HerbivoreRules(((0,0,8),),bite=3,food_limited=True),ids)
    herd.weather = sky
    deer = herd.population[2]
    deer.satiety = 12
    paths = {(0,0):(0,(0,0))}
    leaves = np.array([[3]])
    assert not list(herd._utility_food_choices(paths,deer,leaves,0,None))
    sky.season = "autumn"
    assert list(herd._utility_food_choices(paths,deer,leaves,0,None))
    assert not list(herd._utility_food_choices(paths,deer,leaves*0,0,None))
