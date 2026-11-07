"""Summarize the hourly forecast in data/api/weather_forecast.json."""

import json
from pathlib import Path
from typing import TypedDict, cast


class Wind(TypedDict):
    speed_kmh: float
    direction_deg: int


class Hour(TypedDict):
    time: str
    temperature_c: float
    precipitation_probability: int
    wind: Wind


class Forecast(TypedDict):
    hourly: list[Hour]


def load_forecast(path: Path) -> Forecast:
    with path.open(encoding="utf-8") as f:
        return cast(Forecast, json.load(f))


def rainy_hours(hours: list[Hour], threshold: int = 50) -> list[str]:
    return [h["time"] for h in hours if h["precipitation_probability"] >= threshold]


def max_wind(hours: list[Hour]) -> float:
    return max(h["wind"]["speed_kmh"] for h in hours)


hours = load_forecast(Path("data/api/weather_forecast.json"))["hourly"]
rainy = rainy_hours(hours)
print(len(rainy), "rainy hours, from", rainy[0], "to", rainy[-1])
print("Max wind:", max_wind(hours), "km/h")

assert len(rainy) == 10
assert all(h["temperature_c"] > -50 for h in hours)
