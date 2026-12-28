import os
import re
from difflib import SequenceMatcher

from .llm import explain
from .parser import parse_pdf


def _norm(name):
    name = re.sub(r"\b(gmbh|ag|kg|ug|co)\b", "", name.lower())
    return " ".join(re.sub(r"[^a-z0-9 ]", "", name).split())


def reconcile(inv, booking, already_seen):
    findings = []
    if already_seen:
        findings.append("duplicate invoice (same supplier and invoice number already processed)")
    if booking is None:
        findings.append("no booking found for this order number")
        return findings
    if inv["amount_cent"] != booking["amount_cent"]:
        diff = (inv["amount_cent"] - booking["amount_cent"]) / 100
        findings.append(f"amount differs: invoice {inv['amount_cent'] / 100:.2f} vs booking "
                        f"{booking['amount_cent'] / 100:.2f} (difference {diff:+.2f} EUR)")
    ratio = SequenceMatcher(None, _norm(inv["supplier"]), _norm(booking["supplier"])).ratio()
    if ratio < 0.7:
        findings.append(f"supplier does not match booking ('{inv['supplier']}' vs '{booking['supplier']}')")
    elif ratio < 1.0:
        findings.append(f"supplier name differs slightly ('{inv['supplier']}' vs '{booking['supplier']}')")
    return findings


def process_invoice(con, filename, inv):
    row = con.execute("SELECT * FROM bookings WHERE po_number=?", (inv["po_number"],)).fetchone()
    booking = dict(row) if row else None
    seen = con.execute("SELECT 1 FROM invoices_in WHERE supplier=? AND invoice_no=?",
                       (inv["supplier"], inv["invoice_no"])).fetchone() is not None
    findings = reconcile(inv, booking, seen)
    status = "ok" if not findings else "review"
    explanation = explain(inv, booking, findings) if findings else ""
    con.execute("""INSERT INTO invoices_in(filename,supplier,invoice_no,po_number,amount_cent,status,findings,explanation)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (filename, inv["supplier"], inv["invoice_no"], inv["po_number"], inv["amount_cent"],
                 status, "; ".join(findings), explanation))
    con.commit()
    return status


def ingest_inbox(con, inbox):
    os.makedirs(inbox, exist_ok=True)
    summary = {"ok": 0, "review": 0, "skipped": 0}
    for name in sorted(os.listdir(inbox)):
        if not name.endswith(".pdf"):
            continue
        if con.execute("SELECT 1 FROM invoices_in WHERE filename=?", (name,)).fetchone():
            summary["skipped"] += 1
            continue
        try:
            inv = parse_pdf(os.path.join(inbox, name))
        except Exception as exc:
            con.execute("INSERT INTO invoices_in(filename,status,findings) VALUES (?,'review',?)",
                        (name, f"unreadable invoice: {exc}"))
            con.commit()
            summary["review"] += 1
            continue
        summary[process_invoice(con, name, inv)] += 1
    return summary
