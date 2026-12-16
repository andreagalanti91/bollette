import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def db():
    """Dati minimi e anonimi, indipendenti da data/bollette.json."""
    return {
        "forniture": {
            "luce": {"fornitore": "Fornitore L", "offerta": "Fix L", "unita": "kWh", "consumo_annuo_stimato": 700,
                     "prezzo_unitario": 0.12, "quota_fissa_mese": 12.0, "scadenza_condizioni": "2027-10-31",
                     "oneri_recesso": "Non previsti"},
            "gas": {"fornitore": "Fornitore G", "offerta": "Fix G", "unita": "Smc", "consumo_annuo_stimato": 200,
                    "prezzo_unitario": 0.40, "quota_fissa_mese": 6.0, "scadenza_condizioni": "2026-12-01",
                    "prezzo_rinnovo_stimato": 0.72, "quota_fissa_rinnovo_stimata": 12.0, "oneri_recesso": "no"},
            "acqua": {"fornitore": "Gestore A", "offerta": "Regolata", "unita": "mc", "consumo_annuo_stimato": 60},
        },
        "bollette": [
            {"id": "l1", "fornitura": "luce", "fornitore": "Fornitore L", "periodo_da": "2026-11-01",
             "periodo_a": "2026-11-30", "emessa": "2026-12-08", "scadenza": "2026-12-28", "importo": 46.74,
             "consumo": 137, "unita": "kWh"},
            {"id": "g1", "fornitura": "gas", "fornitore": "Fornitore G", "periodo_da": "2026-10-01",
             "periodo_a": "2026-11-30", "emessa": "2026-12-02", "scadenza": "2026-12-29", "importo": 56.98,
             "consumo": 30, "unita": "Smc"},
        ],
    }


@pytest.fixture
def offerte():
    return {
        "aggiornato": "2026-12-15", "nota": "test", "dispacciamento_luce": 0.0146,
        "indici": {"PUN": {"valore": 0.25}, "PSV": {"valore": 0.96}},
        "luce": [
            {"fornitore": "Basso fisso", "offerta": "A", "prezzo_unitario": 0.158, "quota_fissa_mese": 7.0},
            {"fornitore": "Indicizzata", "offerta": "B", "indice": "PUN", "spread": 0.008, "quota_fissa_mese": 1.0},
            {"fornitore": "Con avviso", "offerta": "C", "prezzo_unitario": 0.01, "quota_fissa_mese": 0.0, "avviso": "penale"},
        ],
        "gas": [
            {"fornitore": "Gas fisso", "offerta": "D", "prezzo_unitario": 0.76, "quota_fissa_mese": 7.0},
            {"fornitore": "Senza quota", "offerta": "E", "prezzo_unitario": 0.5, "quota_fissa_mese": None},
        ],
    }
