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

## Regole del confronto (revisione del 15/12/2026)

- Condizioni scadute: se il nuovo prezzo non è noto si usa una **stima del rinnovo** (`prezzo_rinnovo_stimato`
  in `data/bollette.json`), segnalata come provvisoria. Va sostituita con i valori della lettera di rinnovo.
- Luce: alle offerte che non dichiarano il dispacciamento incluso si aggiunge il CDISPD della bolletta Acea (0,0146 €/kWh).
- Indicizzate: indice (PUN/PSV dell'ultimo mese) + spread; mostrate con "~" ed escluse dalla "migliore alternativa".
- "Migliore alternativa" = solo prezzo fisso, dati completi e nessun avviso (penali, solo nuovi clienti, dati vecchi).
- Il report mostra anche la sensibilità ai consumi: con quali consumi annui conviene cambiare.

## Online (GitHub Pages)

`.github/workflows/pages.yml` genera la dashboard e la pubblica su GitHub Pages a ogni push su `main`,
il 1° di ogni mese e a richiesta (Actions → "Dashboard su GitHub Pages" → Run workflow).
Una volta sola: Settings → Pages → Source: **GitHub Actions**. Su repository privato Pages richiede un piano
GitHub a pagamento (Pro), e il sito pubblicato è comunque raggiungibile da chiunque abbia il link
(non contiene nome, indirizzo, POD/PDR o numeri cliente; ha `noindex`).

## Test

`python -m pytest -q`: calcoli (`tests/test_core.py`), parser PDF su testo sintetico (`tests/test_importa_pdf.py`)
e dashboard nel browser a 360/390/1280 px con Playwright (`tests/test_dashboard.py`, che controlla anche
che non finiscano dati personali nella pagina pubblica). In CI girano a ogni push; su `main` la dashboard
si pubblica solo se passano.

## Skill usate (ricerca con find-skills)

- `vercel-labs/agent-skills@web-design-guidelines`: revisione della dashboard (accessibilità, focus, titoli, `translate="no"`).
- `naplesblue/apple-design-skill` (apple-liquid-glass): superfici unificate, vetro solo dove i livelli si sovrappongono (barra in alto).
- `anthropics/skills@webapp-testing`: test Playwright in Python della dashboard.
- `anthropics/skills@pdf`: riferimento per l'estrazione dai PDF (qui con `pdftotext`).
