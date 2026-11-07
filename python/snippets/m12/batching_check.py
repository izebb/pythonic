"""Ask mypy which types it infers for the generic helpers."""

from typing import reveal_type

from batching import Window, batches, first

readings = [21.0, 21.9, 21.4, 21.7, 22.1]
customer_ids = ("C00001", "C00002", "C00003")

reveal_type(first(readings))
reveal_type(first(customer_ids))
reveal_type(batches(customer_ids, 2))

window = Window[float](3)
for value in readings:
    window.push(value)
reveal_type(window.latest())
window.push("22.4")
