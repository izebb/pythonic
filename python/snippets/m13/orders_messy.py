import json, os
from typing import Optional


def count_big_orders(path, min_amount = 100.0):
    f = open(path)
    data = json.load(f)
    f.close()
    counts = {}
    for c in data["customers"]:
        if c.get("orders") == None: continue
        for o in c["orders"]:
            if o["amount"] >= min_amount:
                counts[c["customer_id"]] = counts.get(c["customer_id"], 0) + 1
    return counts


def top_customer(counts: dict) -> Optional[str]:
    if len(counts) == 0:
        return None
    return max(counts, key=counts.get)


counts = count_big_orders(os.path.join("data", "customers.json"))
print("Customers with big orders: %d" % len(counts))
print("Most big orders: %s" % top_customer(counts))
