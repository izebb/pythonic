"""store_city.py: print the city of the store named on the command line."""

import csv
import sys

store_id = sys.argv[1] if len(sys.argv) > 1 else "S01"  # default when no argument

with open("data/stores.csv", newline="", encoding="utf-8") as file:
    cities = {row["store_id"]: row["city"] for row in csv.DictReader(file)}

print("Arguments:", sys.argv[1:])
print(f"Store {store_id} is in {cities[store_id]}")
assert store_id in cities
