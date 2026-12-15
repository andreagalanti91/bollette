"""Estrae i dati dalle bollette PDF di Acea Energia (luce) ed Eni Plenitude (gas).

Richiede `pdftotext` (poppler-utils). Riconosce il fornitore dal testo.
"""
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from .importa import _data_breve


def _num(s):
    return float(s.replace(".", "").replace(",", "."))


def testo_pdf(path):
    data = Path(path).read_bytes()
    start = data.find(b"%PDF-")  # alcuni PDF scaricati hanno un BOM UTF-8 davanti
    if start < 0:
        raise ValueError(f"{path}: non è un PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
        tmp.write(data[start:])
        tmp.flush()
        return subprocess.run(["pdftotext", "-layout", tmp.name, "-"],
                              check=True, capture_output=True, text=True).stdout


def _f(pattern, t, conv=None, required=True):
    m = re.search(pattern, t, re.S)
    if not m:
        if required:
            raise ValueError(f"campo non trovato: {pattern}")
        return None
    return conv(m.group(1)) if conv else m.group(1)


def acea(t):
    da, a = re.search(r"Periodo di fatturazione\s+(\d\d/\d\d/\d{4})\s*-\s*(\d\d/\d\d/\d{4})", t).groups()
    bolletta = {
        "fornitura": "luce", "fornitore": "Acea Energia",
        "numero": _f(r"Numero fattura elettronica.*?(\d{9,})", t),
        "periodo_da": _data_breve(da), "periodo_a": _data_breve(a),
        "emessa": _data_breve(_f(r"Data di emissione\s+(\d\d/\d\d/\d{4})", t)),
        "scadenza": _data_breve(_f(r"Totale da pagare\s+Scadenza.*?(\d\d/\d\d/\d{4})", t)),
        "importo": _f(r"TOTALE DA PAGARE\s+([\d.,]+)", t, _num),
        "consumo": _f(r"Consumo fatturato nel periodo di fatturazione\s+([\d.,]+) kWh", t, _num),
        "unita": "kWh",
    }
    tariffa = {
        "offerta": _f(r"Nome offerta\s+(.+?)\s*\n", t).strip(),
        "prezzo_unitario": round(_f(r"Corrispettivo per il consumo\s+\w+\s+€/kWh\s+([\d,]+)", t, _num)
                                 + (_f(r"CDISPD\s+\w+\s+€/kWh\s+([\d,]+)", t, _num, False) or 0), 6),
        "quota_fissa_mese": _f(r"di cui spesa per vendita energia elettrica\s+1 mese\s+([\d,]+)", t, _num),
        "scadenza_condizioni": _data_breve(_f(r"Data scadenza condizioni economiche\s+(\d\d/\d\d/\d{4})", t)),
        "consumo_annuo_bolletta": None,
        "oneri_recesso": _f(r"Oneri di recesso anticipato\s+(.+?)\s*\n", t, None, False),
    }
    m = re.search(r"Consumo annuo aggiornato\s+([\d.,]+) kWh", t)
    if m:
        # Acea riporta il consumo da inizio anno: prendo l'intervallo di date piu lungo
        # vicino al dato (l'altro e il periodo della bolletta) e lo riporto a 12 mesi.
        vicino = t[m.end():m.end() + 1500]
        intervalli = [(date.fromisoformat(_data_breve(a)), date.fromisoformat(_data_breve(b)), a, b)
                      for a, b in re.findall(r"(\d\d/\d\d/\d{4})\s*-\s*(\d\d/\d\d/\d{4})", vicino)]
        if intervalli:
            da, a, sda, sa = max(intervalli, key=lambda x: x[1] - x[0])
            giorni = (a - da).days + 1
            tariffa["consumo_annuo_bolletta"] = round(_num(m.group(1)) / giorni * 365)
            tariffa["consumo_annuo_nota"] = f"{m.group(1)} kWh dal {sda} al {sa} (da bolletta), riportati a 12 mesi."
    return bolletta, tariffa


def eni(t):
    da, a = re.search(r"Periodo di fatturazione: dal (\d\d/\d\d/\d{4}) al (\d\d/\d\d/\d{4})", t).groups()
    bolletta = {
        "fornitura": "gas", "fornitore": "Eni Plenitude",
        "numero": _f(r"Fattura elettronica numero (\d+)", t),
        "periodo_da": _data_breve(da), "periodo_a": _data_breve(a),
        "emessa": _data_breve(_f(r"Data di emissione (\d\d/\d\d/\d{4})", t)),
        "scadenza": _data_breve(_f(r"Totale da pagare entro il (\d\d/\d\d/\d{4})", t)),
        "importo": _f(r"Totale da pagare per questa bolletta\s+([\d.,]+)", t, _num),
        "consumo": _f(r"Consumo fatturato\s+(\d+)", t, _num),
        "unita": "Smc",
    }
    stimati = _f(r"di cui stimati (\d+) Smc", t, _num, False)
    if stimati:
        bolletta["consumo_stimato"] = stimati
    box = re.search(r"Corrispettivo Gas\s+Sconto Domiciliazione\s+([\d,]+) €/smc\s+(-?[\d,]+) €/smc", t)
    if box:
        corr, sconto = _num(box.group(1)), _num(box.group(2))
    else:
        corr, sconto = _f(r"Corrispettivo Gas\s+tipo prezzo.*?€/Smc\s+([\d,]+)", t, _num), 0
    tariffa = {
        "offerta": _f(r"Nome offerta: (.+?)\s*\n", t).strip(),
        "prezzo_unitario": round(corr + sconto, 6),
        "quota_fissa_mese": _f(r"parte fissa\s+tipo prezzo.*?€/pdr/mese\s+([\d,]+)", t, _num),
        "scadenza_condizioni": _data_breve(_f(r"Validità condizioni economiche: dal \S+ al (\d\d/\d\d/\d{4})", t)),
        "consumo_annuo_bolletta": _f(r"In un anno hai consumato (\d+) Smc", t, _num, False),
        "consumo_annuo_nota": "Consumo degli ultimi 12 mesi riportato in bolletta.",
        "oneri_recesso": _f(r"Oneri di recesso: (\w+)", t, None, False),
    }
    return bolletta, tariffa


def estrai(path):
    t = testo_pdf(path)
    if "Acea Energia" in t:
        return acea(t)
    if "Plenitude" in t:
        return eni(t)
    raise ValueError("Fornitore non riconosciuto (supportati: Acea luce, Eni Plenitude gas)")
