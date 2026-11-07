"""Regression metrics: mean squared error and the coefficient of determination."""


def _check_lengths(y_true: list[float], y_pred: list[float]) -> None:
    if len(y_true) != len(y_pred):
        raise ValueError(f"lengths differ: {len(y_true)} vs {len(y_pred)}")
    if not y_true:
        raise ValueError("y_true is empty")


def mean_squared_error(y_true: list[float], y_pred: list[float]) -> float:
    """Mean of the squared differences between the truth and the predictions."""
    _check_lengths(y_true, y_pred)
    return sum((t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True)) / len(y_true)


def r2_score(y_true: list[float], y_pred: list[float]) -> float:
    """1 - SS_res / SS_tot: the share of the variance of y that the model explains."""
    _check_lengths(y_true, y_pred)
    mean = sum(y_true) / len(y_true)
    ss_res = sum((t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True))
    ss_tot = sum((t - mean) ** 2 for t in y_true)
    if ss_tot == 0:  # constant y_true: scikit-learn returns 1.0 or 0.0 here
        return 1.0 if ss_res == 0 else 0.0
    return 1 - ss_res / ss_tot
