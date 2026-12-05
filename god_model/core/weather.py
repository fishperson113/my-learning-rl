"""Seeded valley showers, surface moisture and solar time, independent of actor RNG."""
import math

import numpy as np


class ValleyWeather:
    cycle = 96
    duration = 16

    def __init__(self, shape, seed):
        self.rng = np.random.default_rng(np.random.SeedSequence([seed, 411]))
        self.rain = np.zeros(shape, dtype=bool)
        self.wet = np.full(shape, 4, dtype=np.int16)
        self.regions = []
        self.next_shower = int(self.rng.integers(12, 28))
        self.daylight = self.light(0)

    @classmethod
    def light(cls, tick):
        return (1 + math.sin(2 * math.pi * (tick + 4) / cls.cycle)) / 2

    def available(self, region, tick):
        x, y, w, h = region
        return not any(a["end"] > tick and x < rx+rw and rx < x+w and y < ry+rh and ry < y+h
                       for a in self.regions for rx, ry, rw, rh in [a["region"]])

    def start(self, region, tick, source):
        self.regions.append(dict(region=list(region), start=tick, end=tick+self.duration, source=source))

    def advance(self, tick):
        self.regions = [r for r in self.regions if r["end"] > tick]
        if tick >= self.next_shower:
            height, width = self.wet.shape
            w, h = max(1, width//3), max(1, height//3)
            x, y = int(self.rng.integers(width-w+1)), int(self.rng.integers(height-h+1))
            self.start((x, y, w, h), tick, "natural")
            self.next_shower = tick + int(self.rng.integers(29, 49))
        self.daylight = self.light(tick)
        self.rain.fill(False)
        for storm in self.regions:
            x, y, w, h = storm["region"]
            self.rain[y:y+h, x:x+w] = True
        if tick % (3 if self.daylight > .5 else 7) == 0:
            np.maximum(self.wet - 1, 0, out=self.wet)
        self.wet[self.rain] = np.minimum(self.wet[self.rain] + 2, 8)

    def snapshot(self, tick):
        return dict(daylight=round(self.daylight, 5), next_light=round(self.light(tick+1), 5),
                    rain=list(self.regions))
