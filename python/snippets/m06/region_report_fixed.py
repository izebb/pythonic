# region_report.py: revenue of each region as a share of its target.
# The rows are lines from data/sales_raw.csv, where the region text is messy.

targets = {"North": 600.0, "South": 500.0, "East": 650.0, "West": 550.0}

rows = [
    {"order_id": "O000004", "region": "West", "revenue": 224.1},
    {"order_id": "O000005", "region": "East", "revenue": 29.99},
    {"order_id": "O000051", "region": "west", "revenue": 239.96},
]


def revenue_by_region(rows):
    totals = {}
    for row in rows:
        region = row["region"].strip().title()  # " west " -> "West"
        totals[region] = totals.get(region, 0.0) + row["revenue"]
    return totals


def share_of_target(totals):
    return {region: total / targets[region] for region, total in totals.items()}


def main():
    totals = revenue_by_region(rows)
    for region, share in share_of_target(totals).items():
        print(f"{region}: {share:.1%} of target")


if __name__ == "__main__":  # run main() only when started as a script
    main()
