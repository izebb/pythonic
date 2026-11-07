"""units.py: temperature conversions for sensor readings."""


def to_fahrenheit(celsius):
    """Return the temperature in °F."""
    return celsius * 9 / 5 + 32


def main():
    """Self-test with a reading from data/readings.txt."""
    reading = 21.5
    result = to_fahrenheit(reading)
    assert round(result, 1) == 70.7
    print(f"Self-test: {reading} °C is {result:.1f} °F")


if __name__ == "__main__":
    main()
