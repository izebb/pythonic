from datetime import date

from cleaning import clean_row


def test_clean_row(raw_row):
    clean = clean_row(raw_row)
    assert clean["order_date"] == date(2023, 1, 7)
    assert clean["region"] == "North"
    assert clean["product"] == "Chef's Knife Set"
    assert clean["unit_price"] == 129.95
    assert clean["discount"] == 0.0


def test_changes_stay_inside_one_test(raw_row):
    raw_row["region"] = "garbage"
    assert raw_row["region"] == "garbage"


def test_each_test_gets_a_fresh_row(raw_row):
    assert raw_row["region"] == " North "
