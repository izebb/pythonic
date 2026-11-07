"""Aggregate sales rows: totals, groups and rankings."""


def total_revenue(rows):
    """Return the summed revenue of all rows, rounded to cents."""
    return round(sum(row["revenue"] for row in rows), 2)


def revenue_by(rows, column):
    """Return {group: revenue} for one column, largest revenue first."""
    totals = {}
    for row in rows:
        group = row[column]
        totals[group] = totals.get(group, 0.0) + row["revenue"]
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    return {group: round(revenue, 2) for group, revenue in ranked}


def top_n(totals, n):
    """Return the first n items of a ranked {group: value} dict."""
    return dict(list(totals.items())[:n])
