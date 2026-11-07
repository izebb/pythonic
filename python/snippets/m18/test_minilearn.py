"""Unit tests for the module 18 version of minilearn. Run: python -m pytest -q"""

import math

import pytest

from minilearn import (
    Dataset,
    LinearRegression,
    NotFittedError,
    StandardScaler,
    mean_squared_error,
    r2_score,
)


@pytest.fixture
def small_csv(tmp_path):
    path = tmp_path / "small.csv"
    path.write_text("sqft,rating,price\n1000,5,200\n2000,,350\n1500,7,300\n")
    return str(path)


def test_dataset_counts_samples_and_features():
    data = Dataset([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], [1.0, 2.0, 3.0], ["a", "b"])
    assert (data.n_samples, data.n_features) == (3, 2)
    assert data.column("b") == [2.0, 4.0, 6.0]


def test_dataset_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="2 rows but y has 1"):
        Dataset([[1.0], [2.0]], [1.0], ["a"])


def test_from_csv_reads_the_requested_columns(small_csv):
    data = Dataset.from_csv(small_csv, target="price", features=["sqft"])
    assert data.X == [[1000.0], [2000.0], [1500.0]]
    assert data.y == [200.0, 350.0, 300.0]


def test_from_csv_blank_cell_raises_or_is_skipped(small_csv):
    with pytest.raises(ValueError, match="line 3"):
        Dataset.from_csv(small_csv, "price", ["sqft", "rating"])
    data = Dataset.from_csv(small_csv, "price", ["sqft", "rating"], skip_missing=True)
    assert data.n_samples == 2


def test_from_csv_unknown_column(small_csv):
    with pytest.raises(ValueError, match="unknown columns"):
        Dataset.from_csv(small_csv, target="price", features=["area"])


def test_split_at_keeps_the_order():
    data = Dataset([[float(i)] for i in range(5)], [0.0] * 5, ["x"])
    first, rest = data.split_at(3)
    assert first.X == [[0.0], [1.0], [2.0]] and rest.X == [[3.0], [4.0]]


def test_scaler_learns_mean_and_population_std():
    scaler = StandardScaler().fit([[1.0, 10.0], [2.0, 10.0], [3.0, 10.0]])
    assert scaler.mean_ == [2.0, 10.0]
    assert scaler.scale_[0] == pytest.approx(math.sqrt(2 / 3))
    assert scaler.scale_[1] == 1.0  # constant column


def test_scaler_round_trip():
    X = [[1500.0], [2420.0], [980.0]]
    scaler = StandardScaler().fit(X)
    Z = scaler.transform(X)
    assert sum(row[0] for row in Z) == pytest.approx(0.0)
    assert scaler.inverse_transform(Z) == [[pytest.approx(row[0])] for row in X]


def test_not_fitted_errors():
    with pytest.raises(NotFittedError):
        StandardScaler().transform([[1.0]])
    with pytest.raises(NotFittedError):
        LinearRegression().predict([[1.0]])


def test_linear_regression_recovers_an_exact_line():
    X = [[0.0], [1.0], [2.0], [3.0]]
    y = [1.0, 3.0, 5.0, 7.0]  # y = 2x + 1
    model = LinearRegression().fit(X, y)
    assert model.coef_ == pytest.approx(2.0)
    assert model.intercept_ == pytest.approx(1.0)
    assert model.predict([[10.0]]) == [pytest.approx(21.0)]


def test_linear_regression_without_intercept():
    model = LinearRegression(fit_intercept=False).fit([[1.0], [2.0]], [2.0, 4.0])
    assert (model.coef_, model.intercept_) == (pytest.approx(2.0), 0.0)


def test_linear_regression_needs_one_feature():
    with pytest.raises(ValueError, match="exactly 1 feature"):
        LinearRegression().fit([[1.0, 2.0], [3.0, 4.0]], [1.0, 2.0])


@pytest.mark.parametrize(
    ("y_pred", "mse", "r2"),
    [
        ([1.0, 2.0, 3.0], 0.0, 1.0),  # perfect predictions
        ([2.0, 2.0, 2.0], 2 / 3, 0.0),  # always the mean
        ([1.0, 2.0, 5.0], 4 / 3, -1.0),  # worse than the mean
    ],
)
def test_metrics(y_pred, mse, r2):
    y_true = [1.0, 2.0, 3.0]
    assert mean_squared_error(y_true, y_pred) == pytest.approx(mse)
    assert r2_score(y_true, y_pred) == pytest.approx(r2)
