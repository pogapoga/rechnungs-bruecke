import csv
import os
import random

from reportlab.pdfgen import canvas

from app.db import connect

SUPPLIERS = ["Müller Elektro GmbH", "Schneider Metallbau GmbH", "Weber Logistik AG",
             "Fischer Bürobedarf GmbH", "Becker Reinigungsservice GmbH", "Hoffmann Werkzeuge KG"]


def de(cent):
    s = f"{cent / 100:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def write_pdf(path, supplier, invoice_no, po, cent):
    c = canvas.Canvas(path)
    y = 800
    for line in [f"Lieferant: {supplier}", f"Rechnungsnummer: {invoice_no}", f"Bestellnummer: {po}",
                 "Leistung: Lieferung laut Bestellung", f"Betrag: {de(cent)} EUR"]:
        c.drawString(72, y, line)
        y -= 24
    c.save()


def main(n=40, seed=7):
    rnd = random.Random(seed)
    inbox = os.environ.get("INBOX_DIR", "/data/inbox")
    os.makedirs(inbox, exist_ok=True)
    con = connect()
    kinds = ["ok"] * (n - 15) + ["amount"] * 5 + ["duplicate"] * 4 + ["missing"] * 3 + ["typo"] * 3
    rnd.shuffle(kinds)
    truth = []
    for i, kind in enumerate(kinds, start=1):
        supplier, po = rnd.choice(SUPPLIERS), f"PO-{1000 + i}"
        amount, inv_no = rnd.randint(5000, 250000), f"R-{2000 + i}"
        if kind != "missing":
            con.execute("INSERT OR IGNORE INTO bookings(supplier,po_number,amount_cent) VALUES (?,?,?)",
                        (supplier, po, amount))
        inv_amount = amount + rnd.choice([-1, 1]) * rnd.randint(100, 5000) if kind == "amount" else amount
        inv_supplier = supplier.replace("e", "a", 1) if kind == "typo" else supplier
        name = f"inv_{i:03d}.pdf"
        write_pdf(os.path.join(inbox, name), inv_supplier, inv_no, po, inv_amount)
        truth.append((name, 0 if kind == "duplicate" else int(kind != "ok"), kind))
        if kind == "duplicate":
            dup = f"inv_{i:03d}_dup.pdf"
            write_pdf(os.path.join(inbox, dup), inv_supplier, inv_no, po, inv_amount)
            truth.append((dup, 1, "duplicate"))
    con.commit()
    with open(os.path.join(inbox, "truth.csv"), "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["filename", "flagged", "kind"])
        w.writerows(truth)
    print(f"{len(truth)} invoices written to {inbox}")


if __name__ == "__main__":
    main()
