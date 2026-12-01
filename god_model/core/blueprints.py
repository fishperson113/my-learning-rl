"""Generation-wide presets. Individuals receive a snapshot when born."""


BLUEPRINT_SPECIES = ("tree", "herbivore", "predator", "mortal", "cultivator")
PRESETS = ("standard", "resilient")
MAX_INT64 = 2**63 - 1


class Blueprints:
    def __init__(self, species):
        self.profiles = {kind: "standard" for kind in species}

    def resilient(self, kind):
        return self.profiles.get(kind) == "resilient"

    def birth_energy(self, kind, base):
        extra = 2 * self.resilient(kind)
        if kind == "mortal":
            extra += 2 * self.resilient("cultivator")
        # Animal and mortal reproduction split the cost evenly.
        maximum = MAX_INT64 if kind == "tree" else MAX_INT64 - 1
        return min(maximum, base + extra)


def resilient_stats(kind, hp, attack, defense):
    if kind == "predator":
        bonuses = 16, 2, 2
    elif kind == "cultivator":
        bonuses = max(1, hp // 5), 1, 1
    else:
        bonuses = max(2, hp // 4), 1, 1
    return tuple(min(MAX_INT64, stat + bonus) for stat, bonus in zip((hp, attack, defense), bonuses, strict=True))
