"""report.py: print the mean line revenue."""

from salesmini.settings import SALES_PATH
from salesmini.stats import mean_revenue

mean = mean_revenue(SALES_PATH)
print(f"Mean line revenue: {mean:.2f} USD")
assert round(mean, 2) == 177.80
