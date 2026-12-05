from god_model.core.combat import CombatStats, exchange, preview_strike, resolve_combat, split_loot


def test_preview_matches_paid_strike_and_retaliation_without_mutating_stats():
    for qi, boost, expected_cost in [(3, True, 0), (4, False, 0), (4, True, 4)]:
        a = CombatStats(8, 10, 4, 1)
        b = CombatStats(3, 9, 2, 2)
        strike = preview_strike(a, b, qi, 4, 3, boost=boost)
        counter = preview_strike(b, a, 4, 4, 3)
        assert (a.hp, b.hp) == (8, 3)
        outcome = resolve_combat(a, b, first_qi=qi, second_qi=4, mana_cost=4,
                                 mana_bonus=3, absorption_percent=50, first_boost=boost)
        assert strike.spent == outcome.first_spent == expected_cost
        assert counter.spent == outcome.second_spent
        assert outcome.damage == (min(8, counter.power), min(3, strike.power))


def test_profile_keeps_wounds_and_each_individual_has_its_own_health():
    first = CombatStats.from_profile("cultivator", 25, 8, 2, resilient=True, missing_hp=7)
    second = CombatStats.from_profile("cultivator", 25, 8, 2, resilient=True)
    first.hp -= 2
    assert (first.max_hp, first.hp, first.attack, first.defense) == (30, 21, 9, 3)
    assert second.hp == 30


def test_exchange_damages_both_and_can_kill_both():
    a = CombatStats(hp=3, max_hp=10, attack=4, defense=1)
    b = CombatStats(hp=3, max_hp=8, attack=4, defense=0)
    result = exchange(a, b)
    assert (result.damage_to_first, result.damage_to_second) == (3, 3)
    assert (a.hp, b.hp) == (0, 0)


def test_defense_reduces_damage_with_a_minimum_of_one():
    a = CombatStats(hp=10, max_hp=10, attack=2, defense=1)
    b = CombatStats(hp=10, max_hp=10, attack=1, defense=4)
    result = exchange(a, b, first_bonus=3)
    assert (result.damage_to_first, result.damage_to_second) == (1, 1)
    assert (a.hp, b.hp) == (9, 9)


def test_passive_target_and_conservative_loot():
    a = CombatStats(hp=10, max_hp=10, attack=2, defense=0)
    b = CombatStats(hp=1, max_hp=10, attack=0, defense=0)
    assert exchange(a, b, second_bonus=100) == (0, 1)
    assert a.alive and not b.alive
    assert split_loot(13, winner_alive=True, absorption_percent=50) == (6, 7)
    assert split_loot(13, winner_alive=False, absorption_percent=50) == (0, 13)


def test_mana_is_returned_and_loot_uses_remaining_reserves():
    a = CombatStats(hp=10, max_hp=10, attack=2, defense=0)
    b = CombatStats(hp=5, max_hp=5, attack=1, defense=0)
    result = resolve_combat(a, b, first_qi=10, second_qi=3,
                            mana_cost=4, mana_bonus=3, absorption_percent=50)
    assert result.damage == (1, 5)
    assert (result.first_qi, result.second_qi) == (7, 0)
    assert (result.first_release, result.second_release) == (4, 2)
    assert result.absorbed == 1
    assert sum((result.first_qi, result.second_qi, result.first_release, result.second_release)) == 13


def test_mutual_defeat_releases_both_reserves_without_loot():
    a = CombatStats(hp=1, max_hp=1, attack=1, defense=0)
    b = CombatStats(hp=1, max_hp=1, attack=1, defense=0)
    result = resolve_combat(a, b, first_qi=5, second_qi=3,
                            mana_cost=2, mana_bonus=1, absorption_percent=100)
    assert (result.first_qi, result.second_qi, result.absorbed) == (0, 0, 0)
    assert (result.first_release, result.second_release) == (5, 3)
