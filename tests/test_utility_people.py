from itertools import count

import numpy as np

from god_model.core.cultivation import Realm
from god_model.core.cultivators import CultivatorConfig, Cultivators
from god_model.core.predators import PredatorRules, Predators


def people_world(terrain, qi, **config):
    from god_model.core.utility import UtilityAI

    terrain = np.array(terrain)
    qi = np.array(qi)
    ids = count(1).__next__
    people = Cultivators(qi, terrain, CultivatorConfig(**config), ids)
    return people, qi, terrain, UtilityAI(42)


def tick(people, qi, terrain, utility, *, predators=None):
    return people.tick(qi, terrain, np.random.default_rng(42), predators=predators, utility=utility)


def test_hungry_mortal_takes_dry_steps_toward_food():
    people, qi, terrain, utility = people_world(
        [[0, 1, 0], [0, 0, 0]], [[8, 0, 40], [0, 0, 0]],
        initial_mortals=((0, 0, 8),), mortal_ecology=True,
    )
    for position in [(1, 0), (1, 1), (1, 2), (0, 2)]:
        tick(people, qi, terrain, utility)
        person = people.people[1]
        assert (person.y, person.x) == position

    before = person.energy
    tick(people, qi, terrain, utility)
    assert person.energy > before
    assert int(qi.sum()) + person.energy == 48


def test_mortal_leaves_food_when_predator_can_kill_it():
    people, qi, terrain, utility = people_world(
        [[0, 0, 0]], [[30, 50, 50]], initial_mortals=((1, 0, 8),), mortal_ecology=True,
    )
    people.melee_range = 1
    predators = Predators(qi, terrain, PredatorRules(((2, 0, 20),), attack=15), people.allocate_id)
    predators.melee_range = 1

    events = tick(people, qi, terrain, utility, predators=predators)
    person = people.people[1]

    assert not events
    assert (person.y, person.x, person.state, person.combat.hp) == (0, 0, "flee", 10)
    assert int(qi.sum()) + person.energy + predators.population.total_energy == 130


def test_reserve_alone_does_not_grant_breakthrough():
    people, qi, terrain, utility = people_world(
        [[3]], [[250]], initial_mortals=((0, 0, 75),), awaken_per_million=1_000_000,
    )
    tick(people, qi, terrain, utility)

    for _ in range(4):
        events = tick(people, qi, terrain, utility)
        assert not any(event["type"] == "breakthrough" for event in events)
        assert people.people[1].realm == Realm.QI_REFINING

    events = tick(people, qi, terrain, utility)
    assert any(event["type"] == "breakthrough" for event in events)
    assert people.people[1].realm == Realm.FOUNDATION
    assert int(qi.sum()) + people.people[1].energy == 250


def test_practice_alone_does_not_grant_breakthrough():
    people, qi, terrain, utility = people_world(
        [[3]], [[33]], initial_mortals=((0, 0, 10),), awaken_per_million=1_000_000,
        uptake=(2, 4, 6),
    )

    for _ in range(6):
        tick(people, qi, terrain, utility)

    assert utility.progress[1] == 12
    assert people.people[1].realm == Realm.QI_REFINING
    assert int(qi.sum()) + people.people[1].energy == 33


def test_cultivator_walks_to_rich_site_before_practicing():
    people, qi, terrain, utility = people_world(
        [[0, 0, 3]], [[20, 0, 200]], initial_mortals=((0, 0, 20),), awaken_per_million=1_000_000,
    )
    tick(people, qi, terrain, utility)

    for x in (1, 2):
        tick(people, qi, terrain, utility)
        assert people.people[1].x == x
        assert utility.progress.get(1, 0) == 0

    tick(people, qi, terrain, utility)
    assert utility.progress[1] == 3
    assert int(qi.sum()) + people.people[1].energy == 220


def test_golden_core_replenishes_reserve_without_draining_the_site():
    people, qi, terrain, utility = people_world(
        [[3]], [[500]], initial_mortals=((0, 0, 30),), awaken_per_million=1_000_000,
    )

    for _ in range(30):
        tick(people, qi, terrain, utility)

    person = people.people[1]
    assert person.realm == Realm.GOLDEN_CORE
    assert int(qi.sum()) + person.energy == 500
    assert qi[0, 0] >= 399
    reserve = person.energy
    tick(people, qi, terrain, utility)
    assert person.energy == reserve
