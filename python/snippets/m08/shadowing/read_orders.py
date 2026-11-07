# shadowing/read_orders.py: wants the standard library csv module.
import csv

print("csv has DictReader:", hasattr(csv, "DictReader"))
