import re
from decimal import Decimal

import pdfplumber


def _cents(text):
    return int((Decimal(text.replace(".", "").replace(",", ".")) * 100).to_integral_value())


def parse_text(text):
    def grab(label):
        m = re.search(rf"{label}:\s*(.+)", text)
        if not m:
            raise ValueError(f"missing field: {label}")
        return m.group(1).strip()

    amount = re.search(r"Betrag:\s*([\d.]+,\d{2})\s*EUR", text)
    if not amount:
        raise ValueError("missing field: Betrag")
    return {"supplier": grab("Lieferant"), "invoice_no": grab("Rechnungsnummer"),
            "po_number": grab("Bestellnummer"), "amount_cent": _cents(amount.group(1))}


def parse_pdf(path):
    with pdfplumber.open(path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    return parse_text(text)
