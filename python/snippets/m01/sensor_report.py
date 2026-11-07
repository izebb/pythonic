# sensor_report.py: a shift report for one temperature sensor.
# The raw values are lines 37-42 of data/readings.txt, copied as text.
# Module 07 reads them from the file; here they are typed in by hand.

import math

# --- Inputs ------------------------------------------------------------
sensor_id = "S1"
location = "server room"
start_hour = 6  # first reading at 06:00
start_minute = 0
interval_minutes = 10  # the sensor logs every 10 minutes
low_limit = 19.0  # valid range from the sensor's data sheet, in °C
high_limit = 23.0

raw_1 = "19.5"
raw_2 = "20.7"
raw_3 = "20.1"
raw_4 = "21.2"
raw_5 = "21.2"
raw_6 = "20.8\n"  # a line read from a file still ends with a line break

# --- Convert -----------------------------------------------------------
r1 = float(raw_1)
r2 = float(raw_2)
r3 = float(raw_3)
r4 = float(raw_4)
r5 = float(raw_5)
r6 = float(raw_6)  # float() ignores the trailing "\n"
count = 6

# --- Compute -----------------------------------------------------------
lowest = min(r1, r2, r3, r4, r5, r6)
highest = max(r1, r2, r3, r4, r5, r6)
spread = highest - lowest
mean_c = (r1 + r2 + r3 + r4 + r5 + r6) / count
mean_f = mean_c * 9 / 5 + 32
change = r6 - r1  # positive means the room got warmer during the shift

# Time of the last reading: the first is at the start, so add count - 1 steps.
start_total = start_hour * 60 + start_minute
last_total = start_total + (count - 1) * interval_minutes
last_hour = last_total // 60
last_minute = last_total % 60

# Range checks: with lowest and highest inside the limits, every reading is.
all_in_range = low_limit <= lowest and highest <= high_limit
warming = change > 0

# --- Report ------------------------------------------------------------
title = f"Sensor report: {sensor_id} ({location})"
print(title)
print("-" * len(title))
print(f"First reading: {start_hour:02d}:{start_minute:02d}")
print(f"Last reading: {last_hour:02d}:{last_minute:02d}")
print(f"Readings: {count} (every {interval_minutes} minutes)")
print(f"Min: {lowest:.1f} °C")
print(f"Max: {highest:.1f} °C")
print(f"Range: {spread:.1f} °C")
print(f"Mean: {mean_c:.2f} °C ({mean_f:.2f} °F)")
print(f"Change first to last: {change:+.1f} °C")
print(f"All in range {low_limit}-{high_limit} °C:", all_in_range)
print("Warming:", warming)

# --- Self-checks -------------------------------------------------------
assert lowest <= mean_c <= highest
assert math.isclose(mean_c, 123.5 / 6)
assert (last_hour, last_minute) == (6, 50)
