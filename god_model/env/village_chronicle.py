"""Observer notes for Summer. Only actual stock, shipments and events enter the story."""


class VillageChronicle:
    def __init__(self):
        self.watches = {}
        self.last_opened = -30

    def observe(self, frame):
        tick = frame["tick"]
        villages = {
            e["id"]: e
            for e in frame["entities"]
            if e["kind"] == "village" and "harvest_available" in e
        }
        notes = []

        def nearest(point):
            if not villages:
                return None
            v = min(
                villages.values(),
                key=lambda v: (
                    abs(v["x"] - point[0]) + abs(v["y"] - point[1]),
                    v["id"],
                ),
            )
            return v if abs(v["x"] - point[0]) + abs(v["y"] - point[1]) <= 3 else None

        def watch(v, reason, actor=None):
            if not v:
                return
            key = v["id"]
            if key in self.watches:
                return
            self.watches[key] = dict(
                tick=tick,
                x=v["x"],
                y=v["y"],
                food=v["food"],
                actor=actor,
                delivered=0,
                harvested=0,
                reason=reason,
            )
            notes.append(
                dict(
                    stage="start",
                    site=key,
                    reason=reason,
                    x=v["x"],
                    y=v["y"],
                    actor=actor,
                    food=v["food"],
                    incoming=v["incoming"].get("food", 0),
                    harvest=v["harvest_available"],
                )
            )
            self.last_opened = tick

        for e in frame["events"]:
            if e["type"] == "village_support":
                v = nearest((e["x"], e["y"]))
                if v and (v["x"], v["y"]) == (e["x"], e["y"]):
                    watch(v, "supply")
            if e["type"] == "entity_moved" and e.get("kind") == "mortal":
                watch(nearest(e["origin"]), "departure", e["entity_id"])
                watch(nearest(e["target"]), "arrival", e["entity_id"])
        if tick - self.last_opened >= 30:
            for k, v in villages.items():
                if k in self.watches or v["state"] == "construction" or v["food"] > 2:
                    continue
                if v["harvest_available"] == 0 or v["incoming"].get("food", 0):
                    watch(v, "soil" if not v["harvest_available"] else "shipment")
                    break
        for key, s in list(self.watches.items()):
            dt = tick - s["tick"]
            if dt == 0:
                continue
            for e in frame["events"]:
                if e.get("site_id") == key and e.get("item") == "food":
                    s["delivered"] += (
                        e.get("amount", 0) if e["type"] == "resource_delivery" else 0
                    )
                    s["harvested"] += (
                        e.get("amount", 0) if e["type"] == "resource_harvest" else 0
                    )
            if dt not in (12, 32):
                continue
            v = villages.get(key)
            notes.append(
                dict(
                    stage="return",
                    site=key,
                    reason=s["reason"],
                    actor=s["actor"],
                    x=s["x"],
                    y=s["y"],
                    elapsed=dt,
                    before=s["food"],
                    food=v["food"] if v else 0,
                    present=bool(v),
                    delivered=s["delivered"],
                    gathered=s["harvested"],
                )
            )
            if dt >= 32 or not v:
                del self.watches[key]
        return notes
