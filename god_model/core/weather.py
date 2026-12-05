"""Global valley climate. Water and snow are independent of the conserved qi ledger."""
import math

import numpy as np


class ValleyWeather:
    cycle = 96
    season_length = 2 * cycle
    duration = 24
    seasons = ("spring", "summer", "autumn", "winter")
    kinds = ("clear", "cloudy", "rain", "storm", "fog", "wind", "heat", "snow")
    # Relative likelihood per season; Heaven can still call any front in any season.
    weights = ((6, 4, 7, 2, 4, 3, 0, 1), (7, 3, 4, 5, 1, 2, 5, 0),
               (5, 5, 4, 2, 5, 6, 1, 1), (4, 5, 1, 1, 3, 4, 0, 8))
    offsets = dict(clear=0, cloudy=-2, rain=-4, storm=-7, fog=-3, wind=-4, heat=12, snow=-9)

    def __init__(self, shape, seed):
        self.rng = np.random.default_rng(np.random.SeedSequence([seed, 411]))
        self.rain = np.zeros(shape, dtype=bool)
        self.wet = np.full(shape, 4, dtype=np.int16)
        self.snowpack = 0
        self.daylight = self.light(0)
        self.season = "spring"
        self.kind = "clear"
        self.source = "natural"
        self.start_tick = 0
        self.next_front = int(self.rng.integers(12, 28))
        self.temperature = self.air_temperature()

    @classmethod
    def light(cls, tick):
        return (1 + math.sin(2 * math.pi * (tick + 4) / cls.cycle)) / 2

    def air_temperature(self):
        base = (15, 27, 13, -4)[self.seasons.index(self.season)]
        temp = base + (self.daylight-.5)*10 + self.offsets[self.kind]
        return round(min(-1., temp) if self.kind == "snow" else temp, 1)

    def start(self, kind, tick, source):
        self.kind, self.source, self.start_tick = kind, source, tick
        self.next_front = tick + self.duration

    def advance(self, tick):
        index = tick // self.season_length % 4
        self.season = self.seasons[index]
        if tick >= self.next_front:
            weights = np.array(self.weights[index], dtype=float)
            kind = str(self.rng.choice(self.kinds, p=weights/weights.sum()))
            self.start(kind, tick, "natural")
            self.next_front += int(self.rng.integers(0, 14))
        self.daylight = self.light(tick)
        self.temperature = self.air_temperature()
        self.rain.fill(self.kind in ("rain", "storm"))
        if self.kind == "snow":
            self.snowpack = min(12, self.snowpack + 1)
        melt = self.temperature > 0 and self.snowpack > 0
        if melt:
            self.snowpack -= 1
        period = 1 if self.temperature >= 32 else 3 if self.daylight > .5 or self.kind == "wind" else 7
        if tick % period == 0:
            np.maximum(self.wet - 1, 0, out=self.wet)
        water = int(melt) + (2 if self.kind == "rain" else 3 if self.kind == "storm" else 0)
        if water:
            np.minimum(self.wet + water, 8, out=self.wet)

    def snapshot(self, tick):
        height, width = self.wet.shape
        rain = [dict(region=[0, 0, width, height], start=self.start_tick,
                     end=self.next_front, source=self.source)] if self.rain[0, 0] else []
        return dict(wetness=round(float(self.wet.mean())/8,3), season_blend=min(1., (tick % self.season_length)/16) if tick >= self.season_length else 1.,
                    daylight=round(self.daylight, 5), next_light=round(self.light(tick+1), 5),
                    season=self.season, weather=self.kind, temperature=self.temperature,
                    snowpack=self.snowpack, source=self.source, since=self.start_tick, rain=rain)
