"""sensorcheck: check the readings of data/sensors.csv against a valid range."""

from .checks import summarize
from .loader import load_readings

__version__ = "1.0.0"
__all__ = ["load_readings", "summarize"]
