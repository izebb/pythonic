import pytest

from regions import normalize_region


@pytest.mark.parametrize("raw", ["North", "north", "NORTH", " North ", "North  "])
def test_north_variants(raw):
    assert normalize_region(raw) == "North"


def test_unknown_region_is_rejected():
    with pytest.raises(ValueError, match="unknown region"):
        normalize_region("Nort")
