"""Foot traffic, permanent paving and walking time on local hauling routes."""

from collections import Counter
from heapq import heappop, heappush


class Roads:
    def __init__(self):
        self.wear = Counter()
        self.paved = set()
        self.shipments = {}
        self.credit = {}
        self.travel_enabled = True

    def enter(self, cell, terrain):
        if terrain[cell] == 0 and cell not in self.paved:
            self.wear[cell] = min(24, self.wear[cell] + 2)

    def maintain(self, tick, terrain, blocked):
        if tick % 24 == 0:
            self.wear = Counter(
                {p: n - 1 for p, n in self.wear.items() if n > 1 and terrain[p] == 0}
            )
        for p in tuple(self.paved):
            if terrain[p] != 0:
                self.paved.remove(p)
                blocked[p] = False

    def cost(self, pos):
        return 2 if pos in self.paved else 3 if self.wear[pos] >= 6 else 4

    def route(self, start, target, terrain, relief, risks):
        """Search a local detour by walking time. Higher risks discourage a route."""
        limit = abs(start[0] - target[0]) + abs(start[1] - target[1]) + 4
        queue = [(0, start)]
        costs, parents = {start: 0}, {}
        while queue:
            cost, pos = heappop(queue)
            if cost != costs[pos]:
                continue
            if pos == target:
                path = []
                while pos != start:
                    path.append(pos)
                    pos = parents[pos]
                return path[::-1]
            y, x = pos
            for q in ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x)):
                r, c = q
                if (
                    not (0 <= r < terrain.shape[0] and 0 <= c < terrain.shape[1])
                    or terrain[q] == 1
                ):
                    continue
                if (
                    abs(r - start[0])
                    + abs(c - start[1])
                    + abs(r - target[0])
                    + abs(c - target[1])
                    > limit
                ):
                    continue
                if relief and relief.blocked(pos, q):
                    continue
                candidate = cost + self.cost(q) + 4 * max(0, risks.get(q, 0))
                if candidate < costs.get(q, float("inf")):
                    costs[q], parents[q] = candidate, pos
                    heappush(queue, (candidate, q))
        return []

    def travel(self, key, person, target, terrain, relief, risks):
        path = self.route((person.y, person.x), target, terrain, relief, risks)
        return self.follow(key, person, path)

    def follow(self, key, person, path):
        """Spend the same walking budget on a planned route or an escape maneuver."""
        if not path:
            return []
        budget = 4 + self.credit.pop(key, 0)
        walked = []
        for p in path[:2]:
            cost = self.cost(p)
            if budget < cost:
                self.credit[key] = budget
                break
            budget -= cost
            person.y, person.x = p
            walked.append(p)
        if len(walked) == 2 and len(path) > 2:
            self.credit[key] = min(3, budget)
        return walked
