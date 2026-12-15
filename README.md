# bollette

Monitor delle bollette di casa (luce Acea, gas Eni Plenitude, acqua Fiora) con confronto
delle tariffe luce e gas rispetto alle offerte di mercato. Solo libreria standard Python.

```
python3 -m bollette report      # riepilogo + confronto mercato nel terminale
python3 -m bollette html        # genera dashboard.html
python3 -m bollette importa-pdf bolletta1.pdf bolletta2.pdf   # PDF Acea luce / Eni gas
python3 -m bollette importa pagina.html --fornitore acea --importo 46.74
```

- `data/bollette.json` – forniture (tariffa attuale, consumo annuo) e bollette importate
- `data/offerte_mercato.json` – istantanea delle migliori offerte (data + fonte per ogni voce)
- `importa` legge il JSON incorporato nelle pagine "bolletta web" (Doxee) linkate nelle email.
  La pagina Acea non contiene il totale: va passato con `--importo` (è nel testo dell'email).

`importa-pdf` aggiunge la bolletta e aggiorna anche la tariffa attuale (prezzo, quota fissa,
scadenza condizioni, consumo annuo) leggendo il box offerta. Richiede `pdftotext` (poppler-utils).
Se le condizioni economiche sono scadute o scadono entro 60 giorni, report e dashboard lo segnalano.

Il confronto considera solo la componente vendita (prezzo × consumo annuo + quota fissa × 12):
trasporto, oneri di sistema e imposte sono regolati e uguali per tutti i fornitori.
L'acqua è solo monitorata (gestore unico).

## Rating e quando cambiare

Ogni tariffa riceve un voto da A a E: costo annuo attuale ÷ migliore offerta di mercato
(A ≤ 1,00 · B ≤ 1,10 · C ≤ 1,25 · D ≤ 1,50 · E oltre). "Quando cambiare" è:
- **Adesso** se le condizioni sono scadute, o se il risparmio supera 25 €/anno e non ci sono penali di recesso;
- altrimenti la data entro cui rifare il confronto: 60 giorni prima della scadenza delle condizioni.

La dashboard è mobile first, tema scuro "liquid glass" ripreso dal progetto radar.
