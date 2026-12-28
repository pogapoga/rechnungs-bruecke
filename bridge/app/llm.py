import os

import requests


def explain(inv, booking, findings):
    """The language model only phrases the explanation. Rules decide; without a model the plain findings are used."""
    fallback = "; ".join(findings)
    url = os.environ.get("OLLAMA_URL")
    if not url:
        return fallback
    prompt = ("Fasse die Abweichungen zwischen Rechnung und Buchung in höchstens zwei kurzen deutschen "
              "Sätzen für einen Sachbearbeiter zusammen. Erfinde nichts.\n"
              f"Rechnung: {inv}\nBuchung: {booking}\nGefundene Abweichungen: {findings}")
    try:
        r = requests.post(f"{url}/api/generate",
                          json={"model": os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"),
                                "prompt": prompt, "stream": False}, timeout=60)
        r.raise_for_status()
        return r.json()["response"].strip() or fallback
    except Exception:
        return fallback
