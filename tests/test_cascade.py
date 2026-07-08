"""Unit tests for cascade flag rules and the adjudication-reply parser.

These pin the two defect fixes measured on 2026-07-08: a reply missing the
Tax key must never blank a correct stage-1 value, and an already-blank Tax
must not be adjudicated on fee wording alone (broke receipt_16).
"""

from src import SCHEMA_COLUMNS
from src.cascade import _parse_tax, flag_reason


def _row(**cells) -> dict:
    return dict.fromkeys(SCHEMA_COLUMNS, "") | cells


# --- _parse_tax: replies that must NOT override stage 1 ---------------------


def test_missing_tax_key_keeps_stage1():
    assert _parse_tax('{"tax_lines": []}') is None


def test_non_dict_json_keeps_stage1():
    assert _parse_tax('["1.45"]') is None
    assert _parse_tax('"1.45"') is None


def test_malformed_json_keeps_stage1():
    assert _parse_tax("no json here") is None


def test_valid_reply_parses():
    assert _parse_tax('{"tax_lines": ["TAX 1.45"], "Tax": "1.45"}') == "1.45"
    assert _parse_tax('{"tax_lines": [], "Tax": ""}') == ""
    assert _parse_tax('{"tax_lines": [], "Tax": null}') == ""


# --- flag_reason ------------------------------------------------------------


def test_two_tax_lines_flag():
    reason, mode = flag_reason(_row(Tax="1.55"), ["TAX 1 1.15", "TAX 4 0.30", "TOTAL 23.19"])
    assert reason and mode == "text"


def test_fee_wording_with_blank_tax_does_not_flag():
    # receipt_16 shape: fees printed, stage-1 Tax correctly blank — leave it alone.
    reason, _ = flag_reason(_row(Tax=""), ["TNC Assessment Fee $1.59", "Total $43.83"])
    assert reason is None


def test_fee_wording_with_nonblank_tax_flags():
    # June failure shape: stage 1 summed fees into Tax.
    reason, mode = flag_reason(_row(Tax="5.02"), ["Booking Fee $2.40", "Total $43.83"])
    assert reason and mode == "text"


def test_customer_service_line_is_not_fee_wording():
    reason, _ = flag_reason(_row(Tax="1.09"), ["Customer Service 800-463-3768", "Total 22.46"])
    assert reason is None


def test_blank_tax_with_printed_tax_line_flags():
    reason, mode = flag_reason(_row(Tax=""), ["Sales Tax 1.09", "Total 22.46"])
    assert reason and mode == "text"


def test_lodging_without_tax_line_escalates_to_image():
    reason, mode = flag_reason(_row(Tax="", Category="Lodging"), ["Room Charge 117.00"])
    assert reason and mode == "image"


def test_clean_receipt_does_not_flag():
    reason, _ = flag_reason(_row(Tax="2.98"), ["SUB TOTAL: 35.95", "Tax 1: 2.98", "TOTAL: $47.02"])
    assert reason is None
