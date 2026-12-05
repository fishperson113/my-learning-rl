"""Shared HP combat and conservative loot accounting."""

from dataclasses import dataclass
from typing import NamedTuple

from .blueprints import resilient_stats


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

    @classmethod
    def from_profile(cls, kind, max_hp, attack, defense, *, resilient=False, missing_hp=0):
        """Build individual stats from a species or realm profile without stacking previous bonuses."""
        if resilient:
            max_hp, attack, defense = resilient_stats(kind, max_hp, attack, defense)
        return cls(max_hp - missing_hp, max_hp, attack, defense)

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


class Strike(NamedTuple):
    power: int  # Damage before clamping to remaining HP.
    spent: int

    def hp_loss(self, remaining_hp):
        return min(remaining_hp, self.power)


def preview_strike(attacker, defender, qi, mana_cost, mana_bonus, *, boost=True):
    """Price a single contact from current stats without mutating either actor."""
    spent = mana_cost if boost and attacker.attack and mana_bonus and qi >= mana_cost else 0
    return Strike(attack_damage(attacker.attack, defender.defense, mana_bonus if spent else 0), spent)


def exchange(first, second, *, first_bonus=0, second_bonus=0):
    """Apply simultaneous damage. An attack stat of zero represents a passive target."""
    if any(type(value) is not int or value < 0 for value in (first_bonus, second_bonus)):
        raise ValueError("Attack bonuses must be nonnegative integers")
    return _apply_exchange(first, second, Strike(attack_damage(first.attack, second.defense, first_bonus), 0),
                           Strike(attack_damage(second.attack, first.defense, second_bonus), 0))


def _apply_exchange(first, second, outgoing, incoming):
    if first is second or not (first.alive and second.alive):
        raise ValueError("Combat requires two distinct living participants")
    to_first = incoming.hp_loss(first.hp)
    to_second = outgoing.hp_loss(second.hp)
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

    outgoing = preview_strike(first, second, first_qi, mana_cost, mana_bonus, boost=first_boost)
    incoming = preview_strike(second, first, second_qi, mana_cost, mana_bonus, boost=second_boost)
    first_spent, second_spent = outgoing.spent, incoming.spent
    damage = _apply_exchange(first, second, outgoing, incoming)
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


def contact_event(attacker_id, attacker, target_id, target, damage, counter_damage):
    """Freeze contact coordinates and both applied HP losses before cleanup."""
    return dict(type="attack", attacker_id=attacker_id, target_id=target_id,
                attacker_x=attacker.x, attacker_y=attacker.y, target_x=target.x, target_y=target.y,
                damage=damage, counter_damage=counter_damage)
