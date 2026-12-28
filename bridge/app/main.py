import html
import os
import sqlite3

from fastapi import Depends, FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from .connector import LegacyConnector
from .db import connect
from .reconcile import ingest_inbox

app = FastAPI(title="Rechnungs-Brücke")

FIELD_HTML = """<html><body style="font-family:sans-serif;max-width:420px;margin:auto">
<h2>Einsatz erfassen</h2>
<form id="f">
Auftrag-ID <input name="auftrag_id" value="A-1001"><br>
Kunde <input name="kunde"><br>Leistung <input name="leistung"><br>Betrag (EUR) <input name="betrag"><br>
<button>Senden</button></form><pre id="out"></pre>
<script>
document.getElementById("f").onsubmit = async (e) => {
  e.preventDefault();
  const d = Object.fromEntries(new FormData(e.target));
  d.betrag = parseFloat(d.betrag.replace(",", "."));
  const r = await fetch("/jobs", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(d)});
  document.getElementById("out").textContent = JSON.stringify(await r.json(), null, 2);
};
</script></body></html>"""


def get_connector():
    return LegacyConnector()


class JobIn(BaseModel):
    auftrag_id: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    kunde: str = Field(min_length=1)
    leistung: str = Field(min_length=1)
    betrag: float = Field(gt=0)


def _submit(con, key, connector):
    row = con.execute("SELECT * FROM jobs WHERE key=?", (key,)).fetchone()
    try:
        nummer = connector.find(key)  # check the target system too, in case our own database was lost
        if nummer is None:
            nummer = connector.create(key, row["kunde"], row["leistung"], row["betrag_cent"])
        con.execute("UPDATE jobs SET status='done', legacy_nummer=?, error=NULL WHERE key=?", (nummer, key))
    except Exception as exc:
        con.execute("UPDATE jobs SET status='failed', error=? WHERE key=?", (str(exc)[:300], key))
    con.commit()
    return {"duplicate": False, **dict(con.execute("SELECT * FROM jobs WHERE key=?", (key,)).fetchone())}


@app.get("/", response_class=HTMLResponse)
def field_app():
    return FIELD_HTML


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/jobs")
def create_job(job: JobIn, connector=Depends(get_connector)):
    con = connect()
    try:
        try:
            con.execute("INSERT INTO jobs(key,kunde,leistung,betrag_cent,status) VALUES (?,?,?,?,'pending')",
                        (job.auftrag_id, job.kunde, job.leistung, round(job.betrag * 100)))
            con.commit()
        except sqlite3.IntegrityError:
            row = con.execute("SELECT * FROM jobs WHERE key=?", (job.auftrag_id,)).fetchone()
            return {"duplicate": True, **dict(row)}
        return _submit(con, job.auftrag_id, connector)
    finally:
        con.close()


@app.post("/jobs/{key}/retry")
def retry(key: str, connector=Depends(get_connector)):
    con = connect()
    try:
        row = con.execute("SELECT status FROM jobs WHERE key=?", (key,)).fetchone()
        if row is None:
            raise HTTPException(404, "unknown job")
        if row["status"] != "failed":
            raise HTTPException(409, "only failed jobs can be retried")
        return _submit(con, key, connector)
    finally:
        con.close()


@app.get("/jobs")
def list_jobs():
    con = connect()
    rows = [dict(r) for r in con.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()]
    con.close()
    return rows


@app.post("/invoices/ingest")
def ingest():
    con = connect()
    try:
        return ingest_inbox(con, os.environ.get("INBOX_DIR", "/data/inbox"))
    finally:
        con.close()


@app.get("/review", response_class=HTMLResponse)
def review():
    con = connect()
    rows = con.execute("SELECT * FROM invoices_in WHERE status='review' AND decision IS NULL ORDER BY id").fetchall()
    con.close()
    body = "".join(
        f"""<tr><td>{r['id']}</td><td>{html.escape(r['supplier'] or '')}</td><td>{html.escape(r['invoice_no'] or '')}</td>
        <td>{(r['amount_cent'] or 0) / 100:.2f}</td>
        <td>{html.escape(r['findings'] or '')}<br><i>{html.escape(r['explanation'] or '')}</i></td>
        <td><form method="post" action="/review/{r['id']}">
        <button name="decision" value="approve">Freigeben</button>
        <button name="decision" value="reject">Ablehnen</button></form></td></tr>""" for r in rows)
    return (f"<html><body style='font-family:sans-serif'><h2>Zu prüfen ({len(rows)})</h2>"
            f"<table border=1 cellpadding=6>{body}</table></body></html>")


@app.post("/review/{inv_id}")
def decide(inv_id: int, decision: str = Form(...)):
    if decision not in ("approve", "reject"):
        raise HTTPException(400, "invalid decision")
    con = connect()
    con.execute("UPDATE invoices_in SET decision=? WHERE id=?", (decision, inv_id))
    con.commit()
    con.close()
    return RedirectResponse("/review", status_code=303)
