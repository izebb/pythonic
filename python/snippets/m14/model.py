"""Train a small churn model on data/customers.csv."""

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "tenure_months",
    "monthly_charges",
    "support_tickets",
    "logins_last_30d",
    "has_autopay",
]
TARGET = "churned"


def train_churn_model(
    customers: pd.DataFrame, seed: int = 42
) -> tuple[Pipeline, pd.DataFrame, pd.Series]:
    """Fit a scaled logistic regression; return it with the held-out test set."""
    X_train, X_test, y_train, y_test = train_test_split(
        customers[FEATURES],
        customers[TARGET],
        test_size=0.25,
        random_state=seed,
        stratify=customers[TARGET],
    )
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(X_train, y_train)
    return model, X_test, y_test
