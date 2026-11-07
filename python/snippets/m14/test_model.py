import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline

from model import train_churn_model


@pytest.fixture(scope="module")
def customers() -> pd.DataFrame:
    return pd.read_csv("data/customers.csv")


@pytest.fixture(scope="module")
def trained(customers: pd.DataFrame) -> tuple[Pipeline, pd.DataFrame, pd.Series]:
    return train_churn_model(customers)


def test_beats_majority_baseline(trained):
    model, X_test, y_test = trained
    baseline = max(y_test.mean(), 1 - y_test.mean())
    assert model.score(X_test, y_test) > baseline


def test_ranks_churners_well(trained):
    model, X_test, y_test = trained
    auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    assert auc > 0.75


def test_probabilities_are_valid(trained):
    model, X_test, _ = trained
    proba = model.predict_proba(X_test)
    assert proba.shape == (len(X_test), 2)
    assert ((proba >= 0) & (proba <= 1)).all()
    np.testing.assert_allclose(proba.sum(axis=1), 1.0)


def test_same_seed_same_model(customers):
    first, _, _ = train_churn_model(customers, seed=42)
    second, _, _ = train_churn_model(customers, seed=42)
    np.testing.assert_array_equal(first[-1].coef_, second[-1].coef_)


def test_missing_feature_fails_loudly(customers):
    with pytest.raises(KeyError, match="logins_last_30d"):
        train_churn_model(customers.drop(columns="logins_last_30d"))
