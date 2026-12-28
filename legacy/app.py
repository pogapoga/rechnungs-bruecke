import csv, io, os, sqlite3
from flask import Flask, Response, redirect, render_template_string, request

DB = os.environ.get("LEGACY_DB", "/data/legacy.db")
app = Flask(__name__)

LIST = """<h2>BrancheSoft - Rechnungen</h2><a href="/new">Neue Rechnung</a>
<table border=1 cellpadding=6><thead><tr><th>Nummer</th><th>Kunde</th><th>Leistung</th><th>Betrag</th></tr></thead><tbody>
{% for r in rows %}<tr><td>{{ r['nummer'] }}</td><td>{{ r['kunde'] }}</td><td>{{ r['leistung'] }}</td><td>{{ '%.2f'|format(r['betrag']) }}</td></tr>{% endfor %}
</tbody></table>"""

FORM = """<h2>Neue Rechnung</h2><form method="post">
Kunde <input id="kunde" name="kunde"><br>Leistung <input id="leistung" name="leistung"><br>
Betrag <input id="betrag" name="betrag"><br><button type="submit">Speichern</button></form>"""


def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS invoices(
        id INTEGER PRIMARY KEY AUTOINCREMENT, nummer TEXT, kunde TEXT, leistung TEXT, betrag REAL)""")
    return con


@app.route("/")
def index():
    con = db()
    rows = con.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()
    con.close()
    return render_template_string(LIST, rows=rows)


@app.route("/new", methods=["GET", "POST"])
def new():
    if request.method == "POST":
        con = db()
        betrag = float(request.form["betrag"].replace(",", "."))
        cur = con.execute("INSERT INTO invoices(kunde, leistung, betrag) VALUES (?,?,?)",
                          (request.form["kunde"], request.form["leistung"], betrag))
        con.execute("UPDATE invoices SET nummer=? WHERE id=?", (f"RE-{cur.lastrowid:04d}", cur.lastrowid))
        con.commit()
        con.close()
        return redirect("/")
    return render_template_string(FORM)


@app.route("/export.csv")
def export():
    con = db()
    rows = con.execute("SELECT nummer, kunde, leistung, betrag FROM invoices ORDER BY id").fetchall()
    con.close()
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["nummer", "kunde", "leistung", "betrag"])
    for r in rows:
        w.writerow([r["nummer"], r["kunde"], r["leistung"], f"{r['betrag']:.2f}"])
    return Response(out.getvalue(), mimetype="text/csv")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
