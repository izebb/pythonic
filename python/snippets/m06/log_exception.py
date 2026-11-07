# log_exception.py: log a failed conversion with its traceback, then carry on.
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
log = logging.getLogger("loader")

raw_values = ["21.7", "n/a", "22.4"]  # lines 1-3 of a readings file
readings = []
for line_number, raw in enumerate(raw_values, start=1):
    try:
        readings.append(float(raw))
    except ValueError:
        log.exception("line %d: cannot parse %r", line_number, raw)
log.info("parsed %d of %d values", len(readings), len(raw_values))
