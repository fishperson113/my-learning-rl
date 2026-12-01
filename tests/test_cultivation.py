import pytest

from god_model.core.cultivation import CultivationRules, Realm


def test_breakthrough_advances_one_realm():
    rules = CultivationRules((20, 60), (1, 2, 3))
    assert rules.breakthrough(Realm.QI_REFINING, 19) == Realm.QI_REFINING
    assert rules.breakthrough(Realm.QI_REFINING, 60) == Realm.FOUNDATION
    assert rules.breakthrough(Realm.FOUNDATION, 60) == Realm.GOLDEN_CORE
    assert rules.breakthrough(Realm.GOLDEN_CORE, 99) == Realm.GOLDEN_CORE


def test_tribulation_survival_and_energy_transfer():
    rules = CultivationRules((20, 60), (1, 2, 3))
    assert rules.tribulation(Realm.FOUNDATION, 20, 40) == (True, 60, 0)
    assert rules.tribulation(Realm.FOUNDATION, 20, 41) == (False, 0, 61)
    with pytest.raises(ValueError):
        rules.tribulation(Realm.FOUNDATION, 20, 0)
