"""Local ranged skirmishes between established cultivators in a faction conflict."""

from .combat import Strike
from .cultivation import Realm
from .settlement_life import faction


BOLT_SPEED = 4


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def visible(terrain, a, b, relief=None):
    previous = a
    for cell in flight_path(a, b):
        if cell != b and terrain[cell] == 2:
            return False
        if relief and relief.raycast(previous, cell, cliffs_only=True) is not None:
            return False
        previous = cell
    return True


def flight_path(a, b):
    """Cells crossed by a straight shot, in travel order, excluding its origin."""
    length = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
    return [
        (
            round(a[0] + (b[0] - a[0]) * i / length),
            round(a[1] + (b[1] - a[1]) * i / length),
        )
        for i in range(1, length + 1)
    ]


def steps(terrain, origin, relief=None):
    y, x = origin
    return [
        (r, c)
        for r, c in ((y - 1, x), (y, x + 1), (y + 1, x), (y, x - 1))
        if 0 <= r < terrain.shape[0]
        and 0 <= c < terrain.shape[1]
        and terrain[r, c] != 1
        and (not relief or not relief.blocked(origin, (r,c)))
    ]


class Skirmish:
    relief = None
    def __init__(self):
        self.contacts = {}
        self.shots = []
        self.setbacks = {}
        self.thunder = ()

    def flee(self, terrain, key, actor, *, sheltered=False, roads=None):
        thunder = () if sheltered else getattr(self, "thunder", ())
        if not self.shots and not thunder:
            return None
        origin = actor.y, actor.x
        volleys = [
            (point, shot.get("caster"))
            for shot in self.shots
            for point in (shot["source"], shot["aim"])
            if distance(origin, point) <= 4 and visible(terrain, origin, point, self.relief)
        ]
        flashes = [point for point, radius in thunder if distance(origin, point) <= radius
                   and visible(terrain, origin, point, self.relief)]
        threats = [point for point, _ in volleys] + flashes
        if not threats:
            return None

        def clearance(pos):
            return min(distance(pos, point) for point in threats)

        dest = max([origin, *steps(terrain, origin, self.relief)], key=clearance)
        shot_id = min(volleys, key=lambda cue: distance(origin,cue[0]))[1] if volleys and not flashes else None
        crossed = []
        if roads and roads.travel_enabled and dest != origin:
            next_cell = max([dest, *steps(terrain, dest, self.relief)], key=clearance)
            path = [dest, next_cell] if next_cell != dest else [dest]
            crossed = roads.follow(key, actor, path)
        else:
            actor.y, actor.x = dest
        actor.state = "flee"
        return dict(
            type="battle_alarm",
            **({"cells": [[x,y] for y,x in crossed]} if crossed else {}),
            **({"threat_id": shot_id} if shot_id is not None else {}),
            **({"cause": "thunder", "sound_x": flashes[0][1], "sound_y": flashes[0][0]} if flashes else {}),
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
        if key in self.setbacks:
            source, attacker = self.setbacks.pop(key)
            occupied = {(p.y, p.x) for p in world.people.values()}
            safe = [
                p
                for p in steps(terrain, origin, self.relief)
                if terrain[p] != 2
                and p not in occupied
                and distance(p, source) > distance(origin, source)
            ]
            danger = {
                c
                for shot in incoming
                if faction(shot["caster"]) != faction(key)
                for c in shot["path"][:BOLT_SPEED]
            }
            dest = max(
                [origin, *safe], key=lambda p: (p not in danger, distance(p, source))
            )
            actor.y, actor.x = dest
            actor.state = "guard" if dest == origin else "move"
            return [
                dict(
                    type="formation_step",
                    id=key,
                    x=dest[1],
                    y=dest[0],
                    from_x=origin[1],
                    from_y=origin[0],
                    target_id=attacker,
                    threat_x=source[1],
                    threat_y=source[0],
                    dodge=False,
                    maneuver="recover" if dest == origin else "retreat",
                )
            ]
        fog = getattr(getattr(world, "weather", None), "kind", "") == "fog"
        allies = []
        enemies = []
        for other_id, other in world.people.items():
            pos = other.y, other.x
            if (
                other_id == key
                or other.realm is None
                or distance(pos, origin) > (3 if fog else 10)
                or not visible(terrain, origin, pos, self.relief)
            ):
                continue
            if faction(other_id) == faction(key):
                allies.append(pos)
            elif other.realm >= Realm.FOUNDATION:
                enemies.append((distance(origin, pos), other_id, pos))
        if not enemies:
            last = self.contacts.pop(key, None)
            if fog and last and last[0] in world.people:
                actor.state = "guard"
                return [dict(type="fog_contact_lost", id=key, target_id=last[0],
                             x=actor.x, y=actor.y, last_x=last[1][1], last_y=last[1][0])]
            return None
        gap, target, aim = min(enemies)
        self.contacts[key] = target, aim
        # Both factions have blade and ranged fighters. An exhausted archer can close.
        bolt = Strike(world.config.mana_cost + int(actor.realm) + 1, world.config.mana_cost)
        blade = key // 2 % 3 == 0 or actor.energy < bolt.spent + 2
        danger = {
            cell
            for shot in incoming
            if faction(shot["caster"]) != faction(key)
            for cell in shot["path"][:BOLT_SPEED]
        }
        can_react = (actor.age + key) % 3 != 0
        dodge = origin in danger and can_react
        occupied = set(allies) | {p for _, _, p in enemies}
        choices = [
            p for p in steps(terrain, origin, self.relief) if p not in occupied and terrain[p] != 2
        ]
        flank = None
        if blade and gap > 1:
            # Approach an open side, with allies already in that lane making it less attractive.
            lateral_axis = int(abs(origin[0] - aim[0]) > abs(origin[1] - aim[1]))
            sides = [
                p for p in steps(terrain, aim, self.relief) if p not in occupied and terrain[p] != 2
            ]

            def lane(pos):
                room = min((distance(pos, ally) for ally in allies), default=4)
                on_flank = pos[lateral_axis] != aim[lateral_axis]
                return (
                    room // 2 + 2 * on_flank,
                    -distance(pos, origin),
                    pos if key % 2 else (-pos[0], -pos[1]),
                )

            flank = max(sides, key=lane, default=None)
            # Corner steps need both shoulders clear to avoid slipping through terrain or a fighter.
            for dy in (-1, 1):
                for dx in (-1, 1):
                    y, x = origin
                    dest = y + dy, x + dx
                    if (
                        (y + dy, x) in choices
                        and (y, x + dx) in choices
                        and (not self.relief or self.relief.raycast(origin, dest) is None)
                        and dest not in occupied
                        and terrain[dest] not in (1, 2)
                    ):
                        choices.append(dest)
        preferred = 1 if blade else 7

        def score(pos):
            clearance = min((distance(pos, a) for a in allies), default=5)
            return (
                not can_react or pos not in danger,
                visible(terrain, pos, aim, self.relief),
                -2
                * (
                    distance(pos, flank)
                    if flank
                    else abs(distance(pos, aim) - preferred)
                )
                + min(clearance, 5),
                min(clearance, 5),
            )

        dest = max([origin, *choices], key=score)
        ready = (actor.age + key) % (2 if blade else 3) == 0
        crowded = any(distance(origin, a) < 4 for a in allies)
        in_range = gap <= (1 if blade else 9)
        if dest != origin and (
            dodge or not in_range or not ready or (crowded and not blade)
        ):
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
                    maneuver="flank"
                    if flank and not dodge
                    else "evade"
                    if dodge
                    else "space",
                )
            ]
        if not ready or not in_range:
            actor.state = "guard"
            return []
        strike = Strike(4 + int(actor.realm), 0) if blade else bolt
        actor.energy -= strike.spent
        path = flight_path(origin, aim) or [aim]
        fired.append(
            dict(
                source=origin,
                aim=aim,
                caster=key,
                target=target,
                path=path,
                blade=blade,
                mana=strike.spent,
                damage=strike.power,
            )
        )
        actor.state = "fight"
        return [
            dict(
                type="blade_windup" if blade else "qi_volley",
                id=key,
                target_id=target,
                x=origin[1],
                y=origin[0],
                aim_x=aim[1],
                aim_y=aim[0],
                amount=strike.spent,
                faction=faction(key),
                ballistic=True,
            )
        ]

    def land(self, world, terrain, qi, incoming, flying):
        events = []
        self.setbacks.clear()
        for shot in incoming:
            previous = shot["source"]
            victim_id = None
            blade = shot["blade"]
            caster = (
                world.people[shot["caster"]] if shot["caster"] in world.people else None
            )
            last_cell = previous
            blocked = False
            for _ in range(min(BOLT_SPEED, len(shot["path"]))):
                y, x = shot["path"].pop(0)
                if self.relief and self.relief.raycast(last_cell, (y, x), cliffs_only=True) is not None:
                    y, x = last_cell
                    blocked = True
                    break
                if terrain[y, x] == 2:
                    blocked = True
                    break
                last_cell = (y, x)
                if blade and (
                    caster is None or distance((caster.y, caster.x), (y, x)) > 1
                ):
                    break
                victim_id = next(
                    (
                        k
                        for k, a in world.people.items()
                        if faction(k) != faction(shot["caster"])
                        and a.realm is not None
                        and (a.y, a.x) == (y, x)
                    ),
                    None,
                )
                if victim_id is not None:
                    break
            if not blade:
                events.append(
                    dict(
                        type="bullet_travel",
                        id=shot["caster"],
                        x=previous[1],
                        y=previous[0],
                        aim_x=x,
                        aim_y=y,
                        faction=faction(shot["caster"]),
                    )
                )
            if shot["path"] and victim_id is None and not blocked:
                shot["source"] = (y, x)
                flying.append(shot)
                continue
            qi[y, x] += shot["mana"]
            victim = world.people[victim_id] if victim_id is not None else None
            damage = Strike(shot["damage"], shot["mana"]).hp_loss(victim.combat.hp) if victim else 0
            events.append(
                dict(
                    type="blade_impact" if blade else "volley_impact",
                    id=shot["caster"],
                    target_id=shot["target"],
                    victim_id=victim_id,
                    x=x,
                    y=y,
                    hit=victim is not None,
                    **({"blocked_by": "terrain"} if blocked else {}),
                    damage=damage,
                )
            )
            if victim:
                victim.combat.hp -= damage
                if blade and damage and victim.combat.alive:
                    self.setbacks[victim_id] = previous, shot["caster"]
                if not victim.combat.alive:
                    events.extend(world._death(qi, victim_id, "combat", victim.energy))
        return events
