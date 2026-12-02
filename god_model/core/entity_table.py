"""ID-ordered entity storage with contiguous columns for simulation state."""

import numpy as np

from .cultivation import Realm


class _Field:
    def __init__(self, name, convert=int):
        self.name = name
        self.convert = convert

    def __get__(self, record, owner):
        if record is None:
            return self
        return self.convert(record.table.columns[self.name][record.slot])

    def __set__(self, record, value):
        record.table.columns[self.name][record.slot] = value


class _CombatView:
    __slots__ = ("table", "slot")
    hp = _Field("hp")
    max_hp = _Field("max_hp")
    attack = _Field("attack")
    defense = _Field("defense")

    def __init__(self, table, slot):
        self.table, self.slot = table, slot

    @property
    def alive(self):
        return self.hp > 0


class _EntityView:
    __slots__ = ("table", "slot")
    x = _Field("x")
    y = _Field("y")
    energy = _Field("energy")
    satiety = _Field("satiety")
    mana_empty_ticks = _Field("mana_empty_ticks")
    age = _Field("age")
    wait = _Field("wait")
    state = _Field("state", str)

    def __init__(self, table, slot):
        self.table, self.slot = table, slot

    @property
    def realm(self):
        code = int(self.table.columns["realm"][self.slot])
        return None if code < 0 else Realm(code)

    @realm.setter
    def realm(self, value):
        self.table.columns["realm"][self.slot] = -1 if value is None else value

    @property
    def combat(self):
        return _CombatView(self.table, self.slot)

    @combat.setter
    def combat(self, stats):
        for field in ("hp", "max_hp", "attack", "defense"):
            self.table.columns[field][self.slot] = getattr(stats, field)

    @property
    def resilient_cultivator(self):
        column = self.table.columns.get("resilient_cultivator")
        return column is not None and bool(column[self.slot])


class EntityTable:
    """Map stable IDs to reusable slots, iterating in allocation order."""

    def __init__(self):
        self._slots = {}
        self._free = list(range(15, -1, -1))
        self.columns = {name: np.zeros(16, dtype=np.int64)
                        for name in ("x", "y", "energy", "satiety", "age", "wait", "hp", "max_hp", "attack", "defense")}
        self.columns["state"] = np.empty(16, dtype="U12")
        self.columns["mana_empty_ticks"] = np.zeros(16, dtype=np.int64)
        self.columns["realm"] = np.empty(16, dtype=np.int8)

    def __len__(self):
        return len(self._slots)

    def __iter__(self):
        return iter(self._slots)

    def __contains__(self, key):
        return key in self._slots

    def __getitem__(self, key):
        return _EntityView(self, self._slots[key])

    def __setitem__(self, key, value):
        if key in self._slots:
            raise ValueError("Entity IDs must be unique")
        if not self._free:
            size = len(self.columns["x"])
            self._free.extend(range(size * 2 - 1, size - 1, -1))
            for name, column in self.columns.items():
                grown = np.zeros(size * 2, dtype=column.dtype)
                grown[:size] = column
                self.columns[name] = grown
        slot = self._free.pop()
        self._slots[key] = slot
        record = _EntityView(self, slot)
        record.x, record.y, record.energy = value.x, value.y, value.energy
        record.satiety = getattr(value, "satiety", 0)
        record.mana_empty_ticks = 0
        record.age, record.wait, record.state = value.age, value.wait, value.state
        record.realm = getattr(value, "realm", None)
        record.combat = value.combat
        resilient = getattr(value, "resilient_cultivator", False)
        if resilient and "resilient_cultivator" not in self.columns:
            self.columns["resilient_cultivator"] = np.zeros(len(self.columns["x"]), dtype=np.bool_)
        if "resilient_cultivator" in self.columns:
            self.columns["resilient_cultivator"][slot] = resilient

    def items(self):
        return ((key, _EntityView(self, slot)) for key, slot in self._slots.items())

    def values(self):
        return (_EntityView(self, slot) for slot in self._slots.values())

    def remove(self, key):
        slot = self._slots.pop(key)
        self.columns["energy"][slot] = 0
        self._free.append(slot)

    @property
    def total_energy(self):
        return int(self.columns["energy"].sum())
