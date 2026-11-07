"""report.py: print the mean line revenue."""

from salesmini.stats import mean_revenue

print(f"Mean line revenue: {mean_revenue('data/sales.csv'):.2f} USD")
