"""stats.py (broken): imports the loader, then defines the constant."""

from .loader import load_revenues

REVENUE_COLUMN = "revenue"


def mean_revenue(path):
    """Return the mean line revenue of a sales CSV file."""
    revenues = load_revenues(path)
    return sum(revenues) / len(revenues)
