"""salesreport: summarize the course sales file from the command line.

Run it with: python -m salesreport data/sales.csv
"""

from .loader import load_sales
from .stats import revenue_by, top_n, total_revenue

__version__ = "0.1.0"
__all__ = ["load_sales", "revenue_by", "top_n", "total_revenue"]
