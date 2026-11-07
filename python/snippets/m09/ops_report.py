"""ops_report.py: a daily operations report from data/logs/app.log.

Settings come from environment variables:
  REPORT_TZ   time zone for displayed times (default: UTC)
  REPORT_DIR  folder for the report file (default: output)
"""

import os
import re
import statistics
import sys
from collections import Counter, defaultdict, namedtuple
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

LOG_PATH = Path("data/logs/app.log")
AUC_THRESHOLD = 0.820

Entry = namedtuple("Entry", ["stamp", "level", "component", "message"])

LINE = re.compile(
    r"""
    ^(?P<stamp>\d{4}-\d{2}-\d{2}\ \d{2}:\d{2}:\d{2},\d{3})\s
    (?P<level>[A-Z]+)\s
    \[(?P<component>\w+)\]\s
    (?P<message>.*)$
    """,
    re.VERBOSE,
)
REQUEST = re.compile(
    r"(?P<ip>[\d.]+) (?P<method>GET|POST) (?P<path>\S+) "
    r"(?P<status>\d{3}) (?P<ms>\d+)ms user=(?P<user>\S+)"
)
RUN = re.compile(r"(?P<event>Starting pipeline|Finished) (?P<run>run-\d{4})")
AUC = re.compile(r"roc_auc=(?P<auc>[\d.]+)")
EMAIL = re.compile(r"(\w)[\w.]*@([\w.]+)")


def parse_log(path):
    """Return the timestamped entries and the number of other lines."""
    entries, other = [], 0
    with open(path, encoding="utf-8") as f:
        for raw in f:
            match = LINE.match(raw.rstrip("\n"))
            if match is None:
                other += 1  # traceback lines have no timestamp
                continue
            stamp = datetime.fromisoformat(match["stamp"]).replace(tzinfo=UTC)
            entries.append(
                Entry(stamp, match["level"], match["component"], match["message"])
            )
    return entries, other


def summarize_api(entries):
    requests = []
    for entry in entries:
        found = REQUEST.fullmatch(entry.message)
        if entry.component == "api" and found is not None:
            requests.append(found.groupdict())
    statuses = Counter(int(r["status"]) // 100 for r in requests)
    latency = sorted(int(r["ms"]) for r in requests)
    endpoints = Counter(r["path"].split("?")[0] for r in requests)
    limited = Counter(r["user"] for r in requests if r["status"] == "429")
    return requests, statuses, latency, endpoints, limited


def summarize_runs(entries):
    times = defaultdict(dict)
    aucs = []
    for entry in entries:
        run = RUN.search(entry.message)
        if run is not None:
            times[run["run"]][run["event"]] = entry.stamp
        auc = AUC.search(entry.message)
        if auc is not None:
            aucs.append(float(auc["auc"]))
    durations = {
        run: (events["Finished"] - events["Starting pipeline"]).total_seconds()
        for run, events in times.items()
        if "Finished" in events
    }
    return times, durations, aucs


def mask(text):
    return EMAIL.sub(r"\1***@\2", text)


def build_report(entries, other, zone):
    lines = []
    day = entries[0].stamp.astimezone(zone).date()
    title = f"Operations report for {day} (times in {zone.key})"
    lines += [title, "=" * len(title)]
    levels = Counter(entry.level for entry in entries)
    lines.append(f"Log lines: {len(entries) + other} ({other} traceback lines)")
    lines.append("Levels: " + ", ".join(f"{k} {v}" for k, v in levels.most_common()))

    requests, statuses, latency, endpoints, limited = summarize_api(entries)
    p95 = statistics.quantiles(latency, n=20)[-1]
    lines.append("")
    lines.append(f"API requests: {len(requests)}")
    for group, label in [(4, "Client errors (4xx)"), (5, "Server errors (5xx)")]:
        share = statuses[group] / len(requests)
        lines.append(f"  {label}: {statuses[group]} ({share:.1%})")
    lines.append(
        f"  Latency median / p95 / max: {statistics.median(latency):.0f} / "
        f"{p95:.0f} / {latency[-1]} ms"
    )
    path, count = endpoints.most_common(1)[0]
    lines.append(f"  Busiest endpoint: {path} ({count} requests)")
    repeat = sorted(
        (item for item in limited.items() if item[1] >= 2),
        key=lambda item: (-item[1], item[0]),  # count, largest first; then email
    )
    lines.append(f"  Users with 2+ rate-limited (429) requests: {len(repeat)}")
    lines += [f"    {mask(user)} {n}" for user, n in repeat]

    times, durations, aucs = summarize_runs(entries)
    longest = max(durations, key=durations.get)
    low = sum(auc < AUC_THRESHOLD for auc in aucs)
    lines.append("")
    lines.append(f"Pipeline runs: {len(times)} started, {len(durations)} finished")
    lines.append(
        f"  Duration mean {statistics.mean(durations.values()):.2f} s, "
        f"longest {longest} ({durations[longest]:.2f} s)"
    )
    lines.append(
        f"  roc_auc min {min(aucs):.3f}, max {max(aucs):.3f}; "
        f"{low} of {len(aucs)} below {AUC_THRESHOLD:.3f}"
    )

    lines.append("")
    lines.append("Errors:")
    for entry in entries:
        if entry.level == "ERROR":
            local = entry.stamp.astimezone(zone).strftime("%H:%M:%S")
            lines.append(f"  {local} [{entry.component}] {mask(entry.message)}")
    return lines


def main():
    zone_name = os.environ.get("REPORT_TZ", "UTC")
    try:
        zone = ZoneInfo(zone_name)
    except ZoneInfoNotFoundError:
        sys.exit(f"unknown time zone in REPORT_TZ: {zone_name!r}")
    entries, other = parse_log(LOG_PATH)
    lines = build_report(entries, other, zone)
    out_dir = Path(os.environ.get("REPORT_DIR", "output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "ops_report.txt"
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nReport written to {out_file.as_posix()}")


if __name__ == "__main__":
    main()
