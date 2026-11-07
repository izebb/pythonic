"""Two mistakes that the Metric and MetricName hints catch."""

from collections.abc import Sequence

from metrics import METRICS, score


def max_error(errors: Sequence[float]) -> float:
    return max(abs(e) for e in errors)


METRICS["max"] = max_error
print(score([3.0, 5.0], [2.5, 5.5], "mse"))
