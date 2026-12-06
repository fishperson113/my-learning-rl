"""Terrain-independent rules for the valley's weather fronts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WeatherRule:
    temperature_offset: int
    seasonal_weights: tuple[int, int, int, int]
    precipitation: bool = False
    flow_divisor: int = 8
    storm_seasons: tuple[str, ...] = ()


# Add ordinary fronts as rows. Append new keys: seeded draws and RL action indices
# rely on this order. Weights run spring through winter; storm_seasons gates powers.
WEATHER_RULES = {
    "clear": WeatherRule(0, (6, 7, 5, 4)),
    "cloudy": WeatherRule(-2, (4, 3, 5, 5)),
    "rain": WeatherRule(-4, (7, 4, 4, 1), precipitation=True, flow_divisor=7),
    "storm": WeatherRule(-7, (0, 5, 4, 0), precipitation=True, storm_seasons=("summer", "autumn")),
    "fog": WeatherRule(-3, (4, 1, 5, 3), flow_divisor=12),
    "wind": WeatherRule(-4, (3, 2, 6, 4), flow_divisor=6),
    "heat": WeatherRule(12, (0, 5, 1, 0)),
    "snow": WeatherRule(-9, (1, 0, 1, 6), precipitation=True, flow_divisor=12),
    "blizzard": WeatherRule(-14, (0, 0, 0, 6), precipitation=True, storm_seasons=("winter",)),
    "dust_storm": WeatherRule(3, (4, 0, 0, 2), storm_seasons=("spring", "winter")),
}
