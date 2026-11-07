"""Tests for the assembled minilearn. Run: python -m pytest -q test_minilearn.py"""

import copy

import pytest

from minilearn import (
    Distance,
    EarlyStopping,
    GradientDescentRegressor,
    History,
    KNNClassifier,
    LinearRegression,
    NotFittedError,
    Pipeline,
    StandardScaler,
    available_models,
    make_model,
    register,
)
from minilearn.dummy import MeanRegressor
from run_minilearn import EXPERIMENTS, main

X_SMALL = [[0.0], [1.0], [2.0], [10.0], [11.0], [12.0]]
Y_SMALL = [0, 0, 0, 1, 1, 1]


def test_factory_builds_registered_models_by_name():
    assert make_model("knn", n_neighbors=3) == KNNClassifier(n_neighbors=3)
    assert available_models() == ["gd", "knn", "linear", "majority", "mean", "scaler"]


def test_factory_lists_the_known_names_for_a_typo():
    with pytest.raises(ValueError, match="unknown model 'kn'; choose from: gd, knn"):
        make_model("kn")


def test_register_rejects_another_class_under_a_taken_name():
    with pytest.raises(ValueError, match="'mean' is already used by MeanRegressor"):
        register("mean")(StandardScaler)


def test_register_accepts_the_same_class_again():
    # a rerun notebook cell or importlib.reload() defines the class a second time
    assert register("mean")(MeanRegressor) is MeanRegressor


@pytest.mark.parametrize("name", available_models())
def test_template_method_validates_input_for_every_model(name):
    with pytest.raises(ValueError, match="row 1 has length 2, expected 1"):
        make_model(name).fit([[1.0], [2.0, 3.0]], [0, 1])


@pytest.mark.parametrize("name", ["gd", "knn", "linear", "majority", "mean"])
def test_predict_before_fit_raises_not_fitted(name):
    with pytest.raises(NotFittedError, match="is not fitted yet; call fit"):
        make_model(name).predict([[1.0]])


def test_knn_accepts_a_name_a_member_or_any_function():
    calls = []

    def recorded(a, b):
        calls.append(1)
        return abs(a[0] - b[0])

    knn = KNNClassifier(n_neighbors=3, distance=recorded).fit(X_SMALL, Y_SMALL)
    assert knn.predict([[1.5], [10.5]]) == [0, 1]
    assert len(calls) == 2 * len(X_SMALL)
    by_name = KNNClassifier(distance="manhattan").fit(X_SMALL, Y_SMALL)
    assert by_name.get_params()["distance"] == "manhattan"
    assert by_name.kneighbors([0.4])[0].index == 0
    assert Distance.MANHATTAN.between([0, 0], [3, 4]) == 7
    with pytest.raises(ValueError, match="unknown distance 'cosine'"):
        KNNClassifier(distance="cosine").fit(X_SMALL, Y_SMALL)


def test_callbacks_observe_the_pipeline_and_every_step_in_order():
    history = History()
    pipe = Pipeline([("scale", StandardScaler()), ("model", KNNClassifier(3))])
    pipe.fit(X_SMALL, Y_SMALL, callbacks=[history])
    names = [f"{event} {name}" for event, name in history.events]
    assert names == [
        "start Pipeline",
        "start StandardScaler",
        "end StandardScaler",
        "start KNNClassifier",
        "end KNNClassifier",
        "end Pipeline",
    ]


def test_early_stopping_works_through_the_template():
    x = [[v] for v in (-1.5, -0.5, 0.5, 1.5)]
    y = [1.0, 2.0, 3.0, 4.0]
    history, stop = History(), EarlyStopping(min_delta=1e-6, patience=2)
    gd = GradientDescentRegressor(learning_rate=0.1, max_epochs=1000)
    gd.fit(x, y, callbacks=[history, stop])
    assert gd.n_epochs_ < 1000 and len(history.losses) == gd.n_epochs_
    assert gd.coef_ == pytest.approx(1.0, abs=1e-3)


def test_pipeline_stores_steps_unchanged_and_validates_in_fit():
    steps = [("model", LinearRegression()), ("scale", StandardScaler())]
    pipe = Pipeline(steps)  # no error yet: scikit-learn style
    assert pipe.steps is steps and pipe.get_params() == {"steps": steps}
    with pytest.raises(TypeError, match="step 'model' must have a transform"):
        pipe.fit([[1.0], [2.0]], [1.0, 2.0])


def test_builder_checks_each_step_early():
    builder = Pipeline.builder().add("scale", StandardScaler())
    with pytest.raises(ValueError, match="already added"):
        builder.add("scale", StandardScaler())
    builder.add("model", LinearRegression()).add("again", StandardScaler())
    with pytest.raises(TypeError, match="step 'model' must have a transform"):
        builder.build()


def test_pipeline_behaves_like_a_container():
    pipe = (
        Pipeline.builder()
        .add("scale", StandardScaler())
        .add("model", LinearRegression())
        .build()
    )
    assert len(pipe) == 2
    assert [name for name, _ in pipe] == ["scale", "model"]
    assert pipe["model"] is pipe[-1]
    assert len(pipe[:1]) == 1
    assert repr(pipe).startswith("Pipeline([\n    ('scale', StandardScaler(")


def test_main_runs_with_an_injected_reader_and_logger():
    customers = [
        {"tenure_months": str(t), "logins_last_30d": str(t % 7), "churned": str(t % 2)}
        for t in range(80)
    ]
    houses = [{"sqft": str(1000 + 10 * i), "price": str(200 + i)} for i in range(20)]

    def fake_read(path):
        return customers if path.endswith("customers.csv") else houses

    experiments = copy.deepcopy(EXPERIMENTS)
    experiments[1]["split"]["n_train"] = 15  # 20 fake houses, not 3,000
    lines = []
    scores = main(read=fake_read, log=lines.append, experiments=experiments)
    assert set(scores) == {"churn", "houses"}
    assert scores["houses"] == pytest.approx(1.0)  # price is exactly linear in sqft
    assert lines[:3] == [
        "== churn ==",
        "Dataset(n_samples=20, features=['tenure_months', 'logins_last_30d'])",
        "Split(n_train=15, n_test=5)",
    ]
    assert sum(line.lstrip().startswith("fit ") for line in lines) == 6
