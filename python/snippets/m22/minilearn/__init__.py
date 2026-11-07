"""minilearn: a tiny scikit-learn-like library in pure Python (module 22).

Importing the package imports every estimator module, and each module
registers its classes. So make_model() knows every model after
`import minilearn`.
"""

from minilearn.base import (
    BaseEstimator,
    ClassifierMixin,
    NotFittedError,
    RegressorMixin,
    TransformerMixin,
    check_is_fitted,
)
from minilearn.callbacks import Callback, EarlyStopping, FitLogger, History
from minilearn.datasets import Dataset, read_csv_records
from minilearn.distances import Distance, euclidean, get_distance, manhattan
from minilearn.dummy import MajorityClassifier, MeanRegressor
from minilearn.linear_model import GradientDescentRegressor, LinearRegression
from minilearn.metrics import (
    ClassificationReport,
    ClassMetrics,
    accuracy_score,
    classification_report,
    confusion_matrix,
    mean_squared_error,
    r2_score,
    root_mean_squared_error,
)
from minilearn.model_selection import Split, train_test_split
from minilearn.neighbors import KNNClassifier, Neighbor
from minilearn.pipeline import Pipeline, PipelineBuilder, check_steps
from minilearn.preprocessing import StandardScaler
from minilearn.registry import available_models, make_model, register

__all__ = [
    "BaseEstimator",
    "Callback",
    "ClassMetrics",
    "ClassificationReport",
    "ClassifierMixin",
    "Dataset",
    "Distance",
    "EarlyStopping",
    "FitLogger",
    "GradientDescentRegressor",
    "History",
    "KNNClassifier",
    "LinearRegression",
    "MajorityClassifier",
    "MeanRegressor",
    "Neighbor",
    "NotFittedError",
    "Pipeline",
    "PipelineBuilder",
    "RegressorMixin",
    "Split",
    "StandardScaler",
    "TransformerMixin",
    "accuracy_score",
    "available_models",
    "check_is_fitted",
    "check_steps",
    "classification_report",
    "confusion_matrix",
    "euclidean",
    "get_distance",
    "make_model",
    "manhattan",
    "mean_squared_error",
    "r2_score",
    "read_csv_records",
    "register",
    "root_mean_squared_error",
    "train_test_split",
]
