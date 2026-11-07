"""stats.py: statistics; depends on loader, never the other way round."""

from .loader import load_revenues


def mean_revenue(path):
    """Return the mean line revenue of a sales CSV file."""
    revenues = load_revenues(path)
    return sum(revenues) / len(revenues)
