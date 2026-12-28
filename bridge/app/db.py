import os
import sqlite3


def connect():
    path = os.environ.get("BRIDGE_DB", "/data/bridge.db")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE IF NOT EXISTS jobs(
        key TEXT PRIMARY KEY, kunde TEXT, leistung TEXT, betrag_cent INTEGER,
        status TEXT, legacy_nummer TEXT, error TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, supplier TEXT, po_number TEXT UNIQUE, amount_cent INTEGER);
    CREATE TABLE IF NOT EXISTS invoices_in(
        id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT UNIQUE, supplier TEXT, invoice_no TEXT,
        po_number TEXT, amount_cent INTEGER, status TEXT, findings TEXT, explanation TEXT, decision TEXT);
    """)
    return con
