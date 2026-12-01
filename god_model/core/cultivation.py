"""Deterministic cultivation and tribulation rules."""

from dataclasses import dataclass
from enum import IntEnum
from typing import NamedTuple


class Realm(IntEnum):
    QI_REFINING = 0
    FOUNDATION = 1
    GOLDEN_CORE = 2


class TribulationResult(NamedTuple):
    survived: bool
    retained_energy: int
    burst_energy: int


@dataclass(frozen=True)
class CultivationRules:
    realm_thresholds: tuple[int, int]
    resistance_multipliers: tuple[int, int, int]

    def __post_init__(self):
        thresholds = tuple(self.realm_thresholds)
        multipliers = tuple(self.resistance_multipliers)
        if len(thresholds) != 2 or len(multipliers) != len(Realm):
            raise ValueError("Expected two thresholds and three multipliers")
        if any(type(value) is not int or value <= 0 for value in (*thresholds, *multipliers)):
            raise ValueError("Thresholds and multipliers must be positive integers")
        if thresholds[0] >= thresholds[1]:
            raise ValueError("Realm thresholds must increase")
        object.__setattr__(self, "realm_thresholds", thresholds)
        object.__setattr__(self, "resistance_multipliers", multipliers)

    def breakthrough(self, realm: Realm, energy: int) -> Realm:
        realm = Realm(realm)
        energy = int(energy)
        if energy < 0:
            raise ValueError("Cultivator energy must be nonnegative")
        if realm < Realm.GOLDEN_CORE and energy >= self.realm_thresholds[realm]:
            return Realm(realm + 1)
        return realm

    def tribulation(self, realm: Realm, energy: int, strike: int) -> TribulationResult:
        realm = Realm(realm)
        energy, strike = int(energy), int(strike)
        if energy < 0 or strike <= 0:
            raise ValueError("Expected nonnegative cultivator energy and positive strike energy")
        combined = energy + strike
        if energy * self.resistance_multipliers[realm] >= strike:
            return TribulationResult(True, combined, 0)
        return TribulationResult(False, 0, combined)
