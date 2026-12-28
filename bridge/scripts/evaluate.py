import csv
import os

os.environ.pop("OLLAMA_URL", None)  # evaluate the rules alone

from app.db import connect  # noqa: E402
from app.reconcile import ingest_inbox  # noqa: E402


def main():
    inbox = os.environ.get("INBOX_DIR", "/data/inbox")
    con = connect()
    ingest_inbox(con, inbox)
    with open(os.path.join(inbox, "truth.csv")) as f:
        truth = {r["filename"]: r["flagged"] == "1" for r in csv.DictReader(f, delimiter=";")}
    flagged = {r["filename"] for r in con.execute("SELECT filename FROM invoices_in WHERE status='review'")}
    tp = sum(1 for n, t in truth.items() if t and n in flagged)
    fp = sum(1 for n, t in truth.items() if not t and n in flagged)
    fn = sum(1 for n, t in truth.items() if t and n not in flagged)
    print(f"true positives {tp}, false positives {fp}, false negatives {fn}")
    print(f"precision {tp / max(tp + fp, 1):.2f}, recall {tp / max(tp + fn, 1):.2f}")


if __name__ == "__main__":
    main()
