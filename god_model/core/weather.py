"""Seasonal valley climate with a conserved ambient qi reserve for severe fronts."""
import base64
import math

import numpy as np


class ValleyWeather:
    cycle = 96
    season_length = 2 * cycle
    duration = 24
    seasons = ("spring", "summer", "autumn", "winter")
    kinds = ("clear", "cloudy", "rain", "storm", "fog", "wind", "heat", "snow", "blizzard", "dust_storm")
    weights = ((6, 4, 7, 0, 4, 3, 0, 1, 0, 4), (7, 3, 4, 5, 1, 2, 5, 0, 0, 0),
               (5, 5, 4, 4, 5, 6, 1, 1, 0, 0), (4, 5, 1, 0, 3, 4, 0, 6, 6, 2))
    storm_seasons = {"storm": ("summer", "autumn"), "blizzard": ("winter",),
                     "dust_storm": ("spring", "winter")}
    offsets = dict(clear=0, cloudy=-2, rain=-4, storm=-7, fog=-3, wind=-4, heat=12, snow=-9,
                   blizzard=-14, dust_storm=3)
    crossing_ice = 12
    storm_capacity = 180
    formation_qi = 24

    def __init__(self, shape, seed):
        self.rng = np.random.default_rng(np.random.SeedSequence([seed, 411]))
        self.rain = np.zeros(shape, dtype=bool)
        self.wet = np.full(shape, 4, dtype=np.int16)
        self.ice_routes = None
        self.surface = None
        self.ice = np.zeros(shape, dtype=np.uint8)
        self.snowpack = 0
        self.daylight = self.light(0)
        self.season = "spring"
        self.kind = self.front = "clear"
        self.storm_qi = 0
        self.center = self.previous_center = (0, 0)
        self.wind = (0, 0)
        self.wind_rng = np.random.default_rng(np.random.SeedSequence([seed, 413]))
        self.drawn = self.returned = 0
        self.front_rng = np.random.default_rng(np.random.SeedSequence([seed, 412]))
        self.phase = "quiet"
        self.flash = None
        self.source = "natural"
        self.start_tick = 0
        self.next_front = int(self.rng.integers(12, 28))
        self.temperature = self.air_temperature()
        self.soil_temperature = self.temperature
        self.leaf_fraction = 1.0

    @classmethod
    def light(cls, tick):
        daylight = (1 + math.sin(math.tau * (tick + 4) / cls.cycle)) / 2
        year = tick / (4 * cls.season_length)
        return daylight ** (1 - .38 * math.sin(math.tau * (year - .125)))

    def air_temperature(self):
        base = (15, 27, 13, -4)[self.seasons.index(self.season)]
        temp = base + (self.daylight-.5)*10 + self.offsets[self.kind] * (self.strength if self.kind in self.storm_seasons else 1.)
        return round(min(-1., temp) if self.kind == "snow" else temp, 1)

    @property
    def strength(self):
        return self.storm_qi / self.storm_capacity

    def allowed(self, kind, tick):
        season = self.seasons[tick // self.season_length % 4]
        return kind in self.kinds and season in self.storm_seasons.get(kind, self.seasons)

    def start(self, kind, tick, source):
        # Keep the old centre until its remaining qi has been returned in advance().
        self.front, self.source, self.start_tick = kind, source, tick
        self.kind = "cloudy" if kind in self.storm_seasons else kind
        self.next_front = tick + self.duration

    def _storm_step(self, tick, qi):
        self.flash = None
        self.drawn = self.returned = 0
        self.previous_center = self.center
        if self.start_tick == tick:
            if self.storm_qi:
                self.returned += self.storm_qi
                qi[self.center] += self.storm_qi
                self.storm_qi = 0
            if self.front in self.storm_seasons:
                self.center = self.previous_center = tuple(int(self.front_rng.integers(size)) for size in qi.shape)
                self.wind = ((-1,0), (0,-1), (1,0), (0,1))[int(self.wind_rng.integers(4))]
                if qi.shape[0] == 1:
                    self.wind = (0, 1 if qi.shape[1] > 1 else 0)
                elif qi.shape[1] == 1:
                    self.wind = (1, 0)
        elif self.front in self.storm_seasons:
            self.wind = tuple(v if 0 <= c+v < n else -v
                              for c,v,n in zip(self.center,self.wind,qi.shape))
            self.center = tuple(c+v for c,v in zip(self.center,self.wind))
        if self.front not in self.storm_seasons:
            self.phase = "quiet"
            return
        y, x = self.center
        # Ordinary dispersion leaves a wake even before the seasonal front expires.
        dispersed = (self.storm_qi + 15) // 16
        self.returned += dispersed
        wake = tuple(min(n-1, max(0, c-3*v)) for c,v,n in zip(self.center,self.wind,qi.shape))
        qi[wake] += dispersed
        self.storm_qi -= dispersed
        # Nearby air feeds the front. Thin air supplies less per tile and tick.
        air = qi[max(0,y-2):y+3, max(0,x-2):x+3]
        supply = np.minimum(2, (air // 12) + (air > 0))
        budget = min(16, self.storm_capacity - self.storm_qi)
        # Rotate donors so no corner has permanent priority.
        offset = tick % air.size
        for i in range(air.size):
            cell = divmod((i + offset) % air.size, air.shape[1])
            take = min(int(supply[cell]), budget)
            air[cell] -= take
            self.drawn += take
            self.storm_qi += take
            budget -= take
            if not budget:
                break
        self.phase = "active" if self.storm_qi >= self.formation_qi else "gathering"
        if self.front == "storm" and self.storm_qi >= 60 and (tick-self.start_tick) % 6 == 0:
            target = tuple(int(self.front_rng.integers(max(0, v-2), min(n, v+3)))
                           for v,n in zip(self.center, qi.shape))
            charge = self.storm_qi // 8
            self.storm_qi -= charge
            self.returned += charge
            qi[target] += charge
            self.flash = dict(x=target[1], y=target[0], qi=charge)
        if self.drawn < self.returned:
            self.phase = "fading"
        if not self.storm_qi:
            self.front = "cloudy"
            self.phase = "quiet"
            self.next_front = tick + self.duration
        self.kind = self.front if self.storm_qi >= self.formation_qi else "cloudy"

    def advance(self, tick, qi=None, terrain=None):
        index = tick // self.season_length % 4
        self.season = self.seasons[index]
        progress = (tick % self.season_length) / self.season_length
        # Drop before winter; reopen buds gradually in spring. First world starts established.
        self.leaf_fraction = (max(0., min(1., (1-progress)*2)) if index == 2 else
                              0. if index == 3 else min(1., progress*3) if index == 0 and tick >= 4*self.season_length else 1.)
        if tick >= self.next_front and not (self.front in self.storm_seasons and self.storm_qi):
            weights = np.array(self.weights[index], dtype=float)
            kind = str(self.rng.choice(self.kinds, p=weights/weights.sum()))
            self.start(kind, tick, "natural")
            self.next_front += int(self.rng.integers(0, 14))
        if qi is not None:
            self._storm_step(tick, qi)
        self.daylight = self.light(tick)
        self.temperature = self.air_temperature()
        precipitating = self.kind in ("snow", "rain", "storm", "blizzard")
        frozen = precipitating and self.temperature <= 0
        self.rain.fill(precipitating and not frozen)
        if frozen:
            self.snowpack = min(12, self.snowpack + 1 + int(self.kind == "blizzard" and self.strength >= .5))
        if terrain is not None:
            surface = terrain == 1
            self.ice[~surface] = 0
            if self.temperature < -1:
                # Sheltered shallows accumulate ice first; open channels take longer.
                bank = np.zeros_like(surface)
                bank[1:] |= ~surface[:-1]
                bank[:-1] |= ~surface[1:]
                bank[:,1:] |= ~surface[:,:-1]
                bank[:,:-1] |= ~surface[:,1:]
                freeze = surface & (bank | (tick % 2 == 0))
                self.ice[freeze] = np.minimum(24, self.ice[freeze] + 1)
            elif self.temperature > 1:
                thaw = self.ice > 0
                self.ice[thaw] -= 1
                self.wet[thaw] = np.minimum(8, self.wet[thaw] + 1)
        melt = self.temperature > 0 and self.snowpack > 0
        if melt:
            self.snowpack -= 1
        period = 1 if self.temperature >= 32 else 3 if self.daylight > .5 or self.kind == "wind" else 7
        if self.kind == "dust_storm":
            period = max(1, round(period * (1 - .8 * self.strength)))
        if tick % period == 0:
            np.maximum(self.wet - (self.ice == 0), 0, out=self.wet)
        self.soil_temperature += (self.temperature - self.soil_temperature) / (10 + 2*self.snowpack)
        water = int(melt) + (2 + int(self.kind == "storm" and self.strength >= .5) if self.rain[0,0] else 0)
        if water:
            np.minimum(self.wet + water, 8, out=self.wet)

    @property
    def qi_flow_divisor(self):
        # Four neighbours can withdraw simultaneously; keep the divisor above four.
        if self.kind in self.storm_seasons:
            return 8 - round(3 * self.strength)
        return {"wind": 6, "rain": 7, "fog": 12, "snow": 12}.get(self.kind, 8)

    def refresh_routes(self, terrain):
        self.surface = terrain
        threshold = self.crossing_ice + (2 if self.temperature > 1 else 0)
        solid = (terrain == 1) & (self.ice >= threshold)
        self.ice_routes = np.where(solid, 0, terrain) if solid.any() else terrain

    def passage(self, terrain):
        return self.ice_routes if self.ice_routes is not None else terrain

    def shore_step(self, pos, relief):
        if (self.surface is None or self.surface[pos] != 1 or not self.ice[pos]
                or self.ice[pos] >= self.crossing_ice + 2 or self.temperature <= 1):
            return None
        # Already on cracking ice: escape across remaining ice to the nearest reachable bank.
        from .utility import _walk
        escape = np.where(self.ice > 0, 0, self.surface)
        return next((step for cell, _, step in _walk(escape,pos,8,relief)
                     if self.surface[cell] != 1), None)

    def snapshot(self, tick):
        height, width = self.wet.shape
        rain = [dict(region=[0, 0, width, height], start=self.start_tick,
                     end=max(tick+1,self.next_front), source=self.source)] if self.rain[0, 0] else []
        return dict(surface_ice=base64.b64encode((self.ice * 10).tobytes()).decode("ascii") if self.ice.any() else "",
                    front=self.front, storm_qi=self.storm_qi, intensity=round(self.strength,4),
                    storm_from=list(reversed(self.previous_center)), wind=list(reversed(self.wind)),
                    storm_drawn=self.drawn, storm_returned=self.returned, storm_phase=self.phase, storm_center=[self.center[1],self.center[0]], lightning=self.flash,
                    qi_flow_divisor=self.qi_flow_divisor, leaf_fraction=round(self.leaf_fraction,3), soil_temperature=round(self.soil_temperature,2),
                    snowfall=self.kind in ("snow","rain","storm","blizzard") and self.temperature<=0, wetness=round(float(self.wet.mean())/8,3), season_blend=min(1., (tick % self.season_length)/16) if tick >= self.season_length else 1.,
                    daylight=round(self.daylight, 5), next_light=round(self.light(tick+1), 5),
                    season=self.season, weather=self.kind, temperature=self.temperature,
                    snowpack=self.snowpack, source=self.source, since=self.start_tick, rain=rain)
