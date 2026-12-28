import csv
import io
import os
import threading

import requests

_lock = threading.Lock()


class LegacyConnector:
    """Talks to a legacy system that has no API: reads its CSV export, writes through the web form."""

    def __init__(self, base_url=None):
        self.base = (base_url or os.environ.get("LEGACY_URL", "http://legacy:5000")).rstrip("/")

    def find(self, key):
        """Check the target system itself: does an invoice with this key already exist?"""
        text = requests.get(f"{self.base}/export.csv", timeout=10).text
        for row in csv.DictReader(io.StringIO(text), delimiter=";"):
            if f"[{key}]" in row["leistung"]:
                return row["nummer"]
        return None

    def create(self, key, kunde, leistung, betrag_cent):
        from playwright.sync_api import sync_playwright  # imported here so tests need no browser

        with _lock, sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(f"{self.base}/new")
                page.fill("#kunde", kunde)
                page.fill("#leistung", f"[{key}] {leistung}")
                page.fill("#betrag", f"{betrag_cent / 100:.2f}")
                page.click("button[type=submit]")
                page.wait_for_url(f"{self.base}/")
                return page.locator("table tbody tr").first.locator("td").first.inner_text()
            finally:
                browser.close()
