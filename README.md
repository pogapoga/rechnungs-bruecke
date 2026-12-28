# Rechnungs-Brücke

Eine Brücke zwischen einer Branchensoftware **ohne API** und modernen Diensten, mit KI-gestütztem Rechnungsabgleich.

## Was das Projekt macht

1. **Branchensoftware ohne API** (`legacy/`): eine kleine Web-Anwendung mit Formular und CSV-Export, wie viele Branchenlösungen.
2. **Brücke für Rechnungen** (`bridge/`): Außendienst-Mitarbeitende erfassen einen Einsatz (Feld-App unter `/`). Die Brücke legt daraus eine Rechnung in der Branchensoftware an, per Browser-Automatisierung (Playwright). Jeder Auftrag hat einen eindeutigen Schlüssel, deshalb kann ein zweiter Klick oder ein Wiederholungsversuch nie doppelt abrechnen. Vor dem Anlegen wird zusätzlich in der Zielsoftware geprüft, ob die Rechnung schon existiert.
3. **Rechnungsabgleich**: Eingehende Lieferantenrechnungen (PDF) werden gelesen und mit den Buchungsdaten verglichen. Feste Regeln prüfen Betrag, Lieferant und Duplikate. Das Sprachmodell (Qwen über Ollama) formuliert nur die Erklärung und entscheidet nichts. Auffällige Fälle landen auf der Prüfseite `/review`, wo ein Mensch freigibt oder ablehnt.

## Starten

Voraussetzungen: Docker Desktop und Git.

```bash
docker compose up --build
docker compose exec bridge python -m scripts.generate_data   # 44 Rechnungen mit eingebauten Fehlern
curl -X POST localhost:8000/invoices/ingest                  # Rechnungen abgleichen
docker compose exec bridge python -m scripts.evaluate        # Precision und Recall
docker compose exec bridge pytest                            # Tests
```

Optional für die Erklärtexte: `ollama pull qwen2.5:3b` auf dem eigenen Rechner (https://ollama.com). Ohne Modell zeigt die Prüfseite die Befunde der Regeln direkt an.

Adressen: Feld-App http://localhost:8000, Branchensoftware http://localhost:5000, Prüfseite http://localhost:8000/review

## Demo

1. In der Feld-App denselben Auftrag zweimal senden: Die Branchensoftware enthält nur eine Rechnung.
2. Branchensoftware stoppen (`docker compose stop legacy`), einen Auftrag senden, Fehler sehen, Dienst starten und mit `POST /jobs/{id}/retry` wiederholen.
3. Rechnungen abgleichen und die Prüfseite durchgehen.

## Architektur und Entscheidungen

- **Eindeutiger Auftragsschlüssel** in der Datenbank plus Prüfung in der Zielsoftware: Schutz vor doppelter Abrechnung, auch wenn die Brücke zwischen den beiden Schritten abstürzt oder ihre Datenbank verloren geht.
- **Regeln entscheiden, das Modell erklärt**: Ergebnisse sind nachvollziehbar und testbar. Ohne Modell funktioniert alles weiter.
- **Mensch im Prozess**: Unsichere Fälle werden nie automatisch freigegeben.
- **Tests** (pytest) für Duplikat-Schutz, Wiederholung fehlgeschlagener Aufträge, Betrags-Parser und Abgleich; CI mit GitHub Actions.

## Auswertung

Mit dem Skript `evaluate` werden die absichtlich eingebauten Fehler (Betragsabweichung, Duplikat, fehlende Buchung, Tippfehler im Lieferantennamen) geprüft. Die Daten sind synthetisch und die Fehlerarten einfach, daher ist das Ergebnis ein Funktionsnachweis und kein Beleg für echte Rechnungen. Mein eigener Lauf: <hier die Zahlen eintragen>

## Grenzen

- Synthetische Daten, eine nachgebaute Branchensoftware, nur ein Rechnungsformat.
- Die Browser-Automatisierung bricht, wenn sich die Oberfläche der Zielsoftware ändert. In der Praxis wäre eine Import-Datei oder Schnittstelle des Herstellers besser, falls vorhanden.
- Das kleine Sprachmodell formuliert nur und kann sich irren; entscheiden tun die Regeln und der Mensch.
