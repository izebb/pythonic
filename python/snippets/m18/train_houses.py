"""Predict house prices from living area with minilearn (module 18)."""

import math

from minilearn import (
    Dataset,
    LinearRegression,
    NotFittedError,
    StandardScaler,
    mean_squared_error,
    r2_score,
)

# 1. Load the data. The houses are sorted by sale date, so the first 2,400
#    sales train the model and the last 600 (the newest) test it.
data = Dataset.from_csv("data/houses.csv", target="price", features=["sqft"])
train, test = data.split_at(2400)
print(f"Loaded {data.n_samples} houses, features {data.feature_names}")
print(f"Train: {train.n_samples} houses, test: {test.n_samples} houses")

# 2. Fit the line on the training set only.
model = LinearRegression().fit(train.X, train.y)
sign = "+" if model.intercept_ >= 0 else "-"
print(f"Model: price = {model.coef_:.2f} * sqft {sign} {abs(model.intercept_):,.0f}")

# 3. Evaluate on the test set and against a baseline that always predicts
#    the mean training price.
pred = model.predict(test.X)
mse = mean_squared_error(test.y, pred)
mean_price = sum(train.y) / train.n_samples
baseline = [mean_price] * test.n_samples
print(f"Test MSE: {mse:,.0f}  RMSE: {math.sqrt(mse):,.0f} USD")
r2, r2_baseline = r2_score(test.y, pred), r2_score(test.y, baseline)
print(f"Test R²: {r2:.3f}  (baseline that predicts the mean: {r2_baseline:.3f})")

# 4. Standardize the feature. The fitted line changes its units, not its predictions.
scaler = StandardScaler().fit(train.X)
scaled_model = LinearRegression().fit(scaler.transform(train.X), train.y)
scaled_pred = scaled_model.predict(scaler.transform(test.X))
print(f"Scaler: mean_ {scaler.mean_[0]:.1f} sqft, scale_ {scaler.scale_[0]:.1f} sqft")
print(f"Scaled model: {scaled_model.coef_:,.0f} USD per standard deviation of sqft")
same = all(math.isclose(a, b) for a, b in zip(pred, scaled_pred, strict=True))
print("Same predictions after scaling:", same)

# 5. Use the model and see the errors that protect it.
for sqft, price in zip([1500, 2500], model.predict([[1500.0], [2500.0]]), strict=True):
    print(f"Predicted price for {sqft:,} sqft: {price:,.0f} USD")
try:
    LinearRegression().predict(test.X)
except NotFittedError as exc:
    print("NotFittedError:", exc)
two = Dataset.from_csv("data/houses.csv", "price", ["sqft", "school_rating"], True)
print(f"Rows kept with skip_missing=True: {two.n_samples}")
try:
    LinearRegression().fit(two.X, two.y)
except ValueError as exc:
    print("ValueError:", exc)

# Self-checks
assert data.n_samples == 3000 and two.n_samples == 2910
assert math.isclose(scaled_model.coef_, model.coef_ * scaler.scale_[0])
round_trip = scaler.inverse_transform(scaler.transform(test.X))
assert all(math.isclose(a[0], b[0]) for a, b in zip(round_trip, test.X, strict=True))
assert r2_baseline < 0 < r2 < 1
