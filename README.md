# bollette

Monitor delle bollette di casa (luce Acea, gas Eni Plenitude, acqua Fiora) con confronto
delle tariffe luce e gas rispetto alle offerte di mercato. Solo libreria standard Python.

```
python3 -m bollette report      # riepilogo + confronto mercato nel terminale
python3 -m bollette html        # genera dashboard.html
python3 -m bollette importa pagina.html --fornitore acea --importo 46.74
```

- `data/bollette.json` – forniture (tariffa attuale, consumo annuo) e bollette importate
- `data/offerte_mercato.json` – istantanea delle migliori offerte (data + fonte per ogni voce)
- `importa` legge il JSON incorporato nelle pagine "bolletta web" (Doxee) linkate nelle email.
  La pagina Acea non contiene il totale: va passato con `--importo` (è nel testo dell'email).

Il confronto considera solo la componente vendita (prezzo × consumo annuo + quota fissa × 12):
trasporto, oneri di sistema e imposte sono regolati e uguali per tutti i fornitori.
L'acqua è solo monitorata (gestore unico).
