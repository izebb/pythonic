from cleaning import clean_product, parse_price


def test_price():
    assert parse_price("$59.99") == 59.99


def check_product():
    assert clean_product(" Air  Purifier ") == "Air Purifier"


def testing_spaces():
    assert clean_product("Non-Slip Yoga Mat ") == "Non-Slip Yoga Mat"


class TestPrices:
    def test_thousands(self):
        assert parse_price("$1,149.00") == 1149.0

    def sample_text(self):
        return "$14.99"


class PriceChecks:
    def test_missing(self):
        assert parse_price("N/A") is None
