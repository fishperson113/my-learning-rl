import numpy as np
from types import SimpleNamespace

from god_model.core.roads import Roads
from god_model.core.cultivators import Cultivators
from god_model.core.utility import Choice


def test_loaded_carrier_takes_quicker_paved_detour_and_obeys_river():
    roads = Roads()
    terrain = np.zeros((3, 6), dtype=int)
    start, target = (1, 0), (1, 5)
    roads.paved.update((0, x) for x in range(6))
    actor = SimpleNamespace(y=1, x=0)
    steps = [roads.travel(1, actor, target, terrain, None, {}) for _ in range(4)]
    assert [p for turn in steps for p in turn] == [(0, x) for x in range(6)] + [target]
    assert (actor.y, actor.x) == target
    terrain[:, 3] = 1
    assert not roads.route(start, target, terrain, None, {})


def test_trail_fades_and_flood_removes_paving():
    roads = Roads()
    land = np.zeros((3, 3), dtype=int)
    occupied = np.zeros((3, 3), dtype=bool)
    for _ in range(3):
        roads.enter((1, 1), land)
    assert roads.cost((1, 1)) == 3
    roads.maintain(24, land, occupied)
    assert roads.cost((1, 1)) == 4
    roads.paved.add((2, 1))
    occupied[2, 1] = True
    land[2, 1] = 1
    roads.maintain(25, land, occupied)
    assert not roads.paved and not occupied.any()


def test_empty_handed_walk_uses_the_destination_beyond_the_first_step():
    roads = Roads()
    roads.paved.update((0, x) for x in range(6))
    people = object.__new__(Cultivators)
    people.resources = SimpleNamespace(roads=roads)
    actor = SimpleNamespace(y=1, x=0)
    land = np.zeros((2, 6), dtype=int)
    target = (1, 5)
    for _ in range(4):
        choice = Choice("seek_food", 1.0, (1, 1), destination=target)
        events = people._walk_mortal(17, actor, choice, land, land, {})
        assert events[0]["purpose"] == "seek_food"
    assert (actor.y, actor.x) == target and actor.state == "move"
