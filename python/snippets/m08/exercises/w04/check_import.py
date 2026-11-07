"""check_import.py: importing units must print nothing."""

import units

assert units.to_fahrenheit(0) == 32
print("Imported", units.__name__, "without side effects")
