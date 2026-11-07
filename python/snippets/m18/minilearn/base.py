"""Shared building blocks. Module 19 adds BaseEstimator and the mixins here."""


class NotFittedError(ValueError):
    """Raised when a model or transformer is used before fit()."""
