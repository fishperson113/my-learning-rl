"""Local ranged skirmishes between established cultivators in a faction conflict."""

from .cultivation import Realm
from .settlement_life import faction


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def visible(terrain, a, b):
    length = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
    return all(
        terrain[
            round(a[0] + (b[0] - a[0]) * i / length),
            round(a[1] + (b[1] - a[1]) * i / length),
        ]
        != 2
        for i in range(1, length)
    )


def steps(terrain, origin):
    y, x = origin
    return [
        (r, c)
        for r, c in ((y - 1, x), (y, x + 1), (y + 1, x), (y, x - 1))
        if 0 <= r < terrain.shape[0]
        and 0 <= c < terrain.shape[1]
        and terrain[r, c] != 1
    ]


class Skirmish:
    def __init__(self):
        self.shots = []

    def flee(self, terrain, key, actor):
        if not self.shots:
            return None
        origin = actor.y, actor.x
        threats = [
            point
            for shot in self.shots
            for point in (shot["source"], shot["aim"])
            if distance(origin, point) <= 4 and visible(terrain, origin, point)
        ]
        if not threats:
            return None

        def clearance(pos):
            return min(distance(pos, point) for point in threats)

        dest = max([origin, *steps(terrain, origin)], key=clearance)
        actor.y, actor.x = dest
        actor.state = "flee"
        return dict(
            type="battle_alarm",
            id=key,
            x=actor.x,
            y=actor.y,
            from_x=origin[1],
            from_y=origin[0],
        )

    def turn(self, world, terrain, key, actor, incoming, fired):
        if actor.realm < Realm.FOUNDATION:
            return None
        origin = actor.y, actor.x
        allies = []
        enemies = []
        for other_id, other in world.people.items():
            pos = other.y, other.x
            if (
                other_id == key
                or other.realm is None
                or distance(pos, origin) > 6
                or not visible(terrain, origin, pos)
            ):
                continue
            if faction(other_id) == faction(key):
                allies.append(pos)
            elif other.realm >= Realm.FOUNDATION:
                enemies.append((distance(origin, pos), other_id, pos))
        if not enemies or len(allies) + len(enemies) < 2:
            return None
        _, target, aim = min(enemies)
        danger = {s["aim"] for s in incoming}
        crowded = min((distance(origin, a) for a in allies), default=8) < 2
        # Alternating volleys leave a beat for footwork. Tight quarters and low
        # reserves still allow the existing melee / cultivation choices.
        fire_now = (
            actor.age + key
        ) % 3 == 0 and actor.energy >= world.config.mana_cost + 2
        dodge = origin in danger and (actor.age + key) % 4 != 0
        if not fire_now or dodge or crowded:
            occupied = set(allies) | {p for _, _, p in enemies}
            choices = [p for p in steps(terrain, origin) if p not in occupied]

            def score(p):
                # Prefer a free firing angle around the opponent, a few cells away.
                gaps = [distance(p, a) for a in allies]
                aligned = sum(
                    (p[0] - aim[0]) * (a[1] - aim[1])
                    == (p[1] - aim[1]) * (a[0] - aim[0])
                    for a in allies
                )
                return (
                    p not in danger,
                    visible(terrain, p, aim),
                    min(min(gaps, default=4), 3) - abs(distance(p, aim) - 4) - aligned,
                )

            dest = max([origin, *choices], key=score)
            if dest != origin:
                actor.y, actor.x = dest
                actor.state = "move"
                return [
                    dict(
                        type="formation_step",
                        id=key,
                        x=dest[1],
                        y=dest[0],
                        from_x=origin[1],
                        from_y=origin[0],
                        dodge=dodge,
                    )
                ]
        if fire_now and distance(origin, aim) <= 6:
            mana = max(1, world.config.mana_cost)
            actor.energy -= mana
            fired.append(
                dict(
                    source=origin,
                    aim=aim,
                    caster=key,
                    target=target,
                    mana=mana,
                    damage=mana + int(actor.realm) + 1,
                )
            )
            actor.state = "fight"
            return [
                dict(
                    type="qi_volley",
                    id=key,
                    target_id=target,
                    x=origin[1],
                    y=origin[0],
                    aim_x=aim[1],
                    aim_y=aim[0],
                    amount=mana,
                    faction=faction(key),
                )
            ]
        if actor.energy < world.config.mana_cost + 2 or distance(origin, aim) < 2:
            return None
        actor.state = "guard"
        return []

    def land(self, world, qi, incoming):
        events = []
        for shot in incoming:
            y, x = shot["aim"]
            qi[y, x] += shot["mana"]
            victim = (
                world.people[shot["target"]] if shot["target"] in world.people else None
            )
            hit = victim is not None and (victim.y, victim.x) == (y, x)
            damage = min(victim.combat.hp, shot["damage"]) if hit else 0
            events.append(
                dict(
                    type="volley_impact",
                    id=shot["caster"],
                    target_id=shot["target"],
                    x=x,
                    y=y,
                    hit=hit,
                    damage=damage,
                )
            )
            if hit:
                victim.combat.hp -= damage
                if not victim.combat.alive:
                    events.extend(
                        world._death(qi, shot["target"], "combat", victim.energy)
                    )
        return events
