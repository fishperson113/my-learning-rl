from dataclasses import dataclass


@dataclass
class Plot:
    owner: int
    warmth: float = 0.
    grain: int = 0

    @property
    def stage(self):
        if self.warmth >= 48 and self.grain:
            return 2
        return 1 if self.warmth >= 16 else 0


class Crops:
    """One finite standing crop on each village field, shared by all workers."""
    def __init__(self):
        self.plots = {}
        self.events = []

    def advance(self, world, weather, terrain, soil):
        sites = ({s.field: s.id for s in world.resources.sites.values() if s.kind == "village"}
                 if world.resources else world.villages)
        for cell, plot in list(self.plots.items()):
            if sites.get(cell) != plot.owner or terrain[cell] == 1:
                soil[cell] += plot.grain
                del self.plots[cell]
        for cell, owner in sites.items():
            if terrain[cell] == 1:
                continue
            plot = self.plots.setdefault(cell, Plot(owner))
            if (plot.stage == 2 or weather.temperature <= 0 or weather.soil_temperature <= 2
                    or weather.snowpack >= 5 or weather.daylight <= .3):
                continue
            if plot.grain < 12:
                y, x = cell
                roots = [(r, c) for r in range(max(0,y-1), min(y+2,soil.shape[0]))
                         for c in range(max(0,x-1), min(x+2,soil.shape[1])) if terrain[r,c] != 1]
                donor = max(roots, key=lambda p: soil[p])
                if soil[donor]:
                    soil[donor] -= 1
                    plot.grain += 1
            if plot.grain:
                plot.warmth += .5 if weather.temperature >= 34 or weather.wet[cell] < 2 else 1
                if plot.stage == 2:
                    self.events.append(dict(type="crop_ripe", id=owner, x=cell[1], y=cell[0], amount=plot.grain))

    def food(self, cell, limit, harvest):
        plot = self.plots.get(cell)
        if not plot or plot.stage != 2:
            return 0
        amount = min(plot.grain, max(0, limit))
        if harvest and amount:
            plot.grain -= amount
            self.events.append(dict(type="crop_harvest", id=plot.owner, x=cell[1], y=cell[0], amount=amount))
            if not plot.grain:
                plot.warmth = 0.
        return amount
