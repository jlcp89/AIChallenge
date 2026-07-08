"""Unit tests for output handling in extract._normalize / _parse_rows.

The normalization mirrors the recipe's prose ("how to handle the model's
output"): a person can apply every rule here by hand.
"""

from src.extract import _normalize, _parse_rows


def test_short_year_gets_century():
    assert _normalize("Date", "08/23/24") == "08/23/2024"


def test_single_digit_month_day_zero_padded():
    assert _normalize("Date", "5/6/2024") == "05/06/2024"


def test_well_formed_date_unchanged():
    assert _normalize("Date", "11/06/2019") == "11/06/2019"


def test_unparseable_date_left_alone():
    assert _normalize("Date", "May 16, 2024") == "May 16, 2024"


def test_money_strips_symbols_and_pads_decimals():
    assert _normalize("Total", "$1,234.5") == "1234.50"
    assert _normalize("Tax", "5") == "5.00"


def test_blank_stays_blank_never_zero():
    assert _normalize("Tax", "") == ""
    assert _normalize("Tip", "  ") == ""


def test_unparseable_money_left_alone():
    assert _normalize("Tax", "n/a") == "n/a"


def test_parse_rows_normalizes_and_blank_falls_back():
    rows = _parse_rows('{"Vendor Name": "X", "Date": "1/2/24", "Total": "$5"}')
    assert rows[0]["Date"] == "01/02/2024"
    assert rows[0]["Total"] == "5.00"
    assert rows[0]["Tax"] == ""
    assert _parse_rows("not json at all")[0]["Vendor Name"] == ""
