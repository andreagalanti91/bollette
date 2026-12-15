"""Estrae i dati dalle pagine "bolletta web" (piattaforma Doxee) di Acea, Eni Plenitude e Fiora.

Uso: salva la pagina aperta dal link nell'email (oppure scaricala con curl) e passala a
`python -m bollette importa <file.html> --fornitore acea|eni|fiora`.
I dati sono nel JSON incorporato nella pagina: qui si cercano i campi noti.
"""
import re
from datetime import datetime

MESI = {m: i for i, m in enumerate(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}


def _num(s):
    return float(s.replace("@", "").replace(".", "").replace(",", ".").strip())


def _data_estesa(s):
    g, m, a = s.strip().split()
    return f"{int(a):04d}-{MESI[m.lower()]:02d}-{int(g):02d}"


def _data_breve(s):
    s = s.strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(s)


def _first(pattern, s, required=True):
    m = re.search(pattern, s)
    if not m:
        if required:
            raise ValueError(f"campo non trovato: {pattern}")
        return None
    return m.group(1)


def acea(html):
    return {
        "fornitura": "luce",
        "fornitore": "Acea Energia",
        "numero": _first(r'"CLIENT_CODE":"(\d+)"', html),
        "periodo_da": _data_estesa(_first(r'"DATE_FROM":"([^"]+)"', html)),
        "periodo_a": _data_estesa(_first(r'"DATE_TO":"(\d+ [A-Za-z]+ \d{4})"', html)),
        "emessa": _first(r'"DATA_EMISSIONE","VALUE":"([\d-]+)"', html),
        "scadenza": _first(r'"EXPIRATION_DATE":"([\d-]+)"', html),
        "importo": None,  # nella pagina c'e solo il dettaglio; preso dall'email
        "consumo": _num(_first(r'"CONSUMPTIONS":\{"TOTAL":"([\d.,@]+)"', html)),
        "unita": "kWh",
        "offerta": _first(r'"TIPOLOGIA_OFFERTA":"([^"]+)"', html, False),
    }


def eni(html):
    gas = html[html.find('"gas":{"utilizzo"'):]
    return {
        "fornitura": "gas",
        "fornitore": "Eni Plenitude",
        "numero": None,
        "periodo_da": _data_breve(_first(r'"data_riferimento_dal":"([^"]+)"', html)),
        "periodo_a": _data_breve(_first(r'"data_riferimento_a":"([^"]+)"', html)),
        "emessa": _data_estesa(_first(r'"data_emissione":"([^"]+)"', html)),
        "scadenza": _data_estesa(_first(r'"data_scadenza":"([^"]+)"', html)),
        "importo": _num(_first(r'"importo_totale":"([\d.,]+)"', html)),
        "consumo": _num(_first(r'"consumo":(\d+(?:\.\d+)?)', gas)),
        "unita": "Smc",
        "offerta": _first(r'"offerta":"([^"]+)"', gas, False),
    }


def fiora(html):
    return {
        "fornitura": "acqua",
        "fornitore": "Acquedotto del Fiora",
        "numero": _first(r'"NUMERO_FATTURA":"(\d+)', html),
        "periodo_da": _data_breve(_first(r'"FATTURAZIONE_DA":"([^"]+)"', html)),
        "periodo_a": _data_breve(_first(r'"FATTURAZIONE_A":"([^"]+)"', html)),
        "emessa": _data_breve(_first(r'"DATA_EMISSIONE":"(\d\d/\d\d/\d\d)"', html)),
        "scadenza": _data_breve(_first(r'"DATA_SCADENZA":"(\d\d/\d\d/\d\d)"', html)),
        "importo": _num(_first(r'"IMPORTO":"([\d.,]+)\s*"', html)),
        "consumo": _num(_first(r'"CONSUMO_FATTURATO":"([\d.,]+)\s*"', html)),
        "unita": "mc",
    }


PARSER = {"acea": acea, "eni": eni, "fiora": fiora}
