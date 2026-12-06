"""Grid traversal shared by movement planners and local perception."""

from collections import deque


def ground_passage(terrain, weather):
    """Select the movement grid for ground actors; keep the physical map for ecology."""
    return weather.passage(terrain) if weather is not None else terrain


# New goals consume this walk or nearby_paths. Keep obstacle checks and equal-distance
# tie breaking here so food search, escape and hauling agree on reachable cells.
def walk(terrain, start, max_distance, relief=None, first_steps=None):
    """Yield cells in distance order, with the first step from the origin."""
    height, width = terrain.shape
    visited = {start}
    queue = deque([(start, 0, start)])
    while queue:
        cell, distance, first = queue.popleft()
        yield cell, distance, first
        if distance == max_distance:
            continue
        y, x = cell
        neighbors = first_steps if distance == 0 and first_steps else ((y-1,x),(y,x-1),(y,x+1),(y+1,x))
        for neighbor in neighbors:
            row, col = neighbor
            if 0 <= row < height and 0 <= col < width and neighbor not in visited and terrain[neighbor] != 1:
                if relief and relief.blocked(cell, neighbor):
                    continue
                visited.add(neighbor)
                queue.append((neighbor, distance + 1, neighbor if distance == 0 else first))


def nearby_paths(terrain, start, max_distance=5, relief=None, first_steps=None):
    """Return distance and first step to each reachable cell in the search radius."""
    return {cell: (distance, first) for cell, distance, first in walk(terrain, start, max_distance, relief, first_steps)}
