from app.parser import parse_text
from app.reconcile import reconcile

BOOK = {"supplier": "Müller Elektro GmbH", "po_number": "PO-1", "amount_cent": 10000}
INV = {"supplier": "Müller Elektro GmbH", "invoice_no": "R-1", "po_number": "PO-1", "amount_cent": 10000}


def test_clean_invoice_has_no_findings():
    assert reconcile(INV, BOOK, False) == []


def test_amount_difference_is_found():
    findings = reconcile({**INV, "amount_cent": 10500}, BOOK, False)
    assert any("amount differs" in f for f in findings)


def test_missing_booking_is_found():
    assert "no booking" in reconcile(INV, None, False)[0]


def test_duplicate_is_found():
    assert any("duplicate" in f for f in reconcile(INV, BOOK, True))


def test_german_amount_is_parsed():
    text = "Lieferant: A GmbH\nRechnungsnummer: R-9\nBestellnummer: PO-9\nBetrag: 1.234,56 EUR"
    assert parse_text(text)["amount_cent"] == 123456
