"""Shared HP combat and conservative loot accounting."""

from dataclasses import dataclass
from typing import NamedTuple


def in_melee_range(first, second, distance):
    return abs(first.x - second.x) + abs(first.y - second.y) <= distance


@dataclass
class CombatStats:
    hp: int
    max_hp: int
    attack: int
    defense: int

    def __post_init__(self):
        if any(type(value) is not int for value in (self.hp, self.max_hp, self.attack, self.defense)):
            raise ValueError("Combat stats must be integers")
        if not (0 <= self.hp <= self.max_hp < 2**63 and self.max_hp > 0
                and 0 <= self.attack < 2**63 and 0 <= self.defense < 2**63):
            raise ValueError("Invalid combat stats")

    @property
    def alive(self):
        return self.hp > 0


class ExchangeResult(NamedTuple):
    damage_to_first: int
    damage_to_second: int


class CombatOutcome(NamedTuple):
    damage: ExchangeResult
    first_qi: int
    second_qi: int
    first_release: int
    second_release: int
    absorbed: int
    first_spent: int
    second_spent: int


def attack_damage(attack, defense, bonus=0):
    """Return damage before capping it at the defender's remaining HP."""
    return max(1, attack + bonus - defense) if attack else 0


def exchange(first, second, *, first_bonus=0, second_bonus=0):
    """Apply simultaneous damage. An attack stat of zero represents a passive target."""
    if first is second or not (first.alive and second.alive):
        raise ValueError("Combat requires two distinct living participants")
    if any(type(value) is not int or value < 0 for value in (first_bonus, second_bonus)):
        raise ValueError("Attack bonuses must be nonnegative integers")
    to_first = min(first.hp, attack_damage(second.attack, first.defense, second_bonus))
    to_second = min(second.hp, attack_damage(first.attack, second.defense, first_bonus))
    first.hp -= to_first
    second.hp -= to_second
    return ExchangeResult(to_first, to_second)


def split_loot(energy, *, winner_alive, absorption_percent):
    """Return energy absorbed by a living winner and energy released on death."""
    if energy < 0 or not 0 <= absorption_percent <= 100:
        raise ValueError("Invalid energy or absorption rate")
    absorbed = energy * absorption_percent // 100 if winner_alive else 0
    return absorbed, energy - absorbed


def resolve_combat(first, second, *, first_qi, second_qi, mana_cost, mana_bonus,
                   absorption_percent, first_boost=True, second_boost=True):
    """Return post-combat qi and deposits at the two original positions.

    The caller applies releases to the world and removes participants whose
    HP reached zero. Cultivator death releases may use the burst distribution.
    """
    values = (first_qi, second_qi, mana_cost, mana_bonus, absorption_percent)
    if any(type(value) is not int for value in values) or min(values) < 0:
        raise ValueError("Combat energy and configuration must be nonnegative integers")
    if absorption_percent > 100 or (mana_bonus and not mana_cost):
        raise ValueError("Invalid absorption rate or mana cost")

    first_spent = mana_cost if first_boost and first.attack and mana_bonus and first_qi >= mana_cost else 0
    second_spent = mana_cost if second_boost and second.attack and mana_bonus and second_qi >= mana_cost else 0
    damage = exchange(first, second, first_bonus=mana_bonus if first_spent else 0,
                      second_bonus=mana_bonus if second_spent else 0)
    first_qi -= first_spent
    second_qi -= second_spent
    first_release, second_release = first_spent, second_spent
    absorbed = 0
    if not first.alive:
        absorbed, released = split_loot(first_qi, winner_alive=second.alive,
                                        absorption_percent=absorption_percent)
        first_release += released
        second_qi += absorbed
        first_qi = 0
    if not second.alive:
        absorbed, released = split_loot(second_qi, winner_alive=first.alive,
                                        absorption_percent=absorption_percent)
        second_release += released
        first_qi += absorbed
        second_qi = 0
    return CombatOutcome(damage, first_qi, second_qi, first_release, second_release,
                         absorbed, first_spent, second_spent)


def record_qi_strike(event, actor_id, actor, spent):
    """Capture paid mana at contact, including a defender who retaliates."""
    if spent:
        realm = getattr(actor, "realm", None)
        event.setdefault("qi_strikes", []).append(dict(id=actor_id, x=actor.x, y=actor.y,
            realm=realm.name.lower() if realm is not None else "", amount=spent))
