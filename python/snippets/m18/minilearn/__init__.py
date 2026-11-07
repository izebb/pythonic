"""minilearn: a tiny scikit-learn-like library in pure Python (module 18 version)."""

from minilearn.base import NotFittedError
from minilearn.datasets import Dataset
from minilearn.linear_model import LinearRegression
from minilearn.metrics import mean_squared_error, r2_score
from minilearn.preprocessing import StandardScaler

__all__ = [
    "Dataset",
    "LinearRegression",
    "NotFittedError",
    "StandardScaler",
    "mean_squared_error",
    "r2_score",
]
