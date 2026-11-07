import os, sys
import json
from typing import List, Dict

def read_values(path, skipped = []):
    f = open(path)
    values = []
    for line in f.readlines():
        try:
            values.append(float(line))
        except:
            skipped.append(line)
    f.close()
    return values, skipped

def summarize(values: List[float]) -> Dict[str, float]:
    if len(values) == 0: return {}
    total = 0
    for i in range(len(values)):
        total = total + values[i]
    return {'count': len(values), 'mean': total/len(values), 'max': max(values)}

values, skipped = read_values(os.path.join('data', 'readings.txt'))
stats = summarize(values)
print("Valid readings: {}".format(stats['count']))
print("Mean: %.2f C" % stats['mean'])
print("Skipped lines: " + str(len(skipped)))
alert = stats['max'] > 22.5
if alert == True:
    print("Warning: max above 22.5 C")
