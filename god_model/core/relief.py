"""Movement barriers between walkable cell centres. Coordinates are (row, column)."""


class Relief:
    def __init__(self, heights):
        self.heights = heights
        self.cliffs = set()
        self.trunks = set()
        h, w = heights.shape
        for y in range(h):
            for x in range(w):
                a = y, x
                for b in ((y + 1, x), (y, x + 1)):
                    if b[0] < h and b[1] < w and abs(int(heights[a]) - int(heights[b])) > 1:
                        self.cliffs.add((a, b))
                        self.cliffs.add((b, a))

    def set_height(self, y, x, height):
        self.heights[y,x] = height
        rows, cols = self.heights.shape
        a = (y,x)
        for b in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0 <= b[0] < rows and 0 <= b[1] < cols:
                for edge in ((a,b),(b,a)):
                    if abs(height-int(self.heights[b])) > 1:
                        self.cliffs.add(edge)
                    else:
                        self.cliffs.discard(edge)

    def refresh_trunks(self, ids):
        self.trunks.clear()
        for y, x in zip(*ids.nonzero()):
            side = 1 if int(ids[y, x]) % 2 else -1
            a, b = (int(y), int(x)), (int(y), int(x) + side)
            self.trunks.update(((a, b), (b, a)))

    def blocked(self, a, b):
        return (a, b) in self.cliffs or (a, b) in self.trunks

    def cliff_between(self, a, b):
        return (a, b) in self.cliffs

    def raycast(self, start, end, *, cliffs_only=False):
        """First barrier on a centre-to-centre grid ray; corner crossings test both shoulders."""
        hits = self.cliff_between if cliffs_only else self.blocked

        y, x = start
        dy, dx = int(end[0] - y), int(end[1] - x)
        if abs(dy) + abs(dx) == 1:
            return end if hits(start, end) else None
        sy, sx = (dy > 0) - (dy < 0), (dx > 0) - (dx < 0)
        ny, nx = abs(dy), abs(dx)
        iy = ix = 0
        while iy < ny or ix < nx:
            a = y, x
            cross = (2 * ix + 1) * ny - (2 * iy + 1) * nx
            if cross == 0:
                b = y + sy, x + sx
                for shoulder in ((y + sy, x), (y, x + sx)):
                    if hits(a, shoulder) or hits(shoulder, b):
                        return b
            elif cross < 0:
                b = y, x + sx
            else:
                b = y + sy, x
            if hits(a, b):
                return b
            iy += b[0] != y
            ix += b[1] != x
            y, x = b
        return None
