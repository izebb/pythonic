"""Run scikit-learn's estimator checks on the rebuilt minilearn classes."""

from sklearn.utils.estimator_checks import parametrize_with_checks

from minilearn_np import MiniKNNClassifier, MiniStandardScaler


@parametrize_with_checks([MiniStandardScaler(), MiniKNNClassifier()])
def test_sklearn_compatible(estimator, check):
    check(estimator)
