"""Caricamento dati, calcolo spese e confronto con le offerte di mercato."""
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BOLLETTE_FILE = DATA / "bollette.json"
OFFERTE_FILE = DATA / "offerte_mercato.json"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _d(s):
    return date.fromisoformat(s)


def giorni(b):
    return (_d(b["periodo_a"]) - _d(b["periodo_da"])).days + 1


def costo_mensile(b):
    """Importo riportato a 30 giorni, per confrontare bollette di periodi diversi."""
    return b["importo"] / giorni(b) * 30


def ultime_bollette(db):
    """L'ultima bolletta (per fine periodo) di ogni fornitura."""
    ultime = {}
    for b in db["bollette"]:
        cur = ultime.get(b["fornitura"])
        if cur is None or b["periodo_a"] > cur["periodo_a"]:
            ultime[b["fornitura"]] = b
    return ultime


def costo_annuo_vendita(prezzo, quota_fissa_mese, consumo_annuo):
    """Solo la parte che cambia tra fornitori: energia + quota fissa di vendita."""
    if prezzo is None:
        return None
    return prezzo * consumo_annuo + (quota_fissa_mese or 0) * 12


def confronto(db, offerte, fornitura):
    """Classifica tariffa attuale + offerte di mercato per costo annuo stimato."""
    f = db["forniture"][fornitura]
    consumo = f["consumo_annuo_stimato"]
    righe = [{
        "fornitore": f["fornitore"],
        "offerta": f["offerta"] + " (ATTUALE)",
        "prezzo_unitario": f.get("prezzo_unitario"),
        "quota_fissa_mese": f.get("quota_fissa_mese"),
        "attuale": True,
        "fonte": "bolletta",
    }]
    for o in offerte.get(fornitura, []):
        righe.append(dict(o, attuale=False))
    for r in righe:
        r["costo_annuo"] = costo_annuo_vendita(r["prezzo_unitario"], r["quota_fissa_mese"], consumo)
        r["incompleta"] = r["quota_fissa_mese"] is None
    righe.sort(key=lambda r: (r["incompleta"], r["costo_annuo"] is None, r["costo_annuo"] or 0))
    attuale = next(r for r in righe if r["attuale"])
    for r in righe:
        r["risparmio_annuo"] = (
            attuale["costo_annuo"] - r["costo_annuo"]
            if r["costo_annuo"] is not None and attuale["costo_annuo"] is not None else None
        )
    migliore = next((r for r in righe if not r["incompleta"]), righe[0])
    return {"consumo_annuo": consumo, "unita": f["unita"], "righe": righe,
            "migliore": migliore, "attuale": attuale}


def soglia_convenienza(a, b):
    """Consumo annuo sotto il quale l'offerta b (quota fissa piu bassa) batte a."""
    dp = b["prezzo_unitario"] - a["prezzo_unitario"]
    df = ((a["quota_fissa_mese"] or 0) - (b["quota_fissa_mese"] or 0)) * 12
    if dp <= 0 or df <= 0:
        return None
    return df / dp


def avviso_condizioni(fornitura, oggi=None):
    """Avviso se le condizioni economiche attuali sono scadute o in scadenza (60 giorni)."""
    sc = fornitura.get("scadenza_condizioni")
    if not sc:
        return None
    oggi = oggi or date.today()
    gg = (_d(sc) - oggi).days
    if gg <= 0:
        return (f"ATTENZIONE: condizioni economiche scadute il {sc}. Il prezzo usato è quello vecchio: "
                "verifica le nuove condizioni (lettera di rinnovo) e aggiorna i dati.")
    if gg <= 60:
        return f"Condizioni economiche in scadenza il {sc} (tra {gg} giorni): ricontrolla il confronto."
    return None


# Giorni prima della scadenza entro cui avviare il cambio: lo switch richiede 30-60 giorni.
ANTICIPO_CAMBIO = 60
SOGLIA_RISPARMIO = 25  # EUR/anno sotto cui un cambio non vale la fatica

RATING = [  # (rapporto massimo costo attuale / migliore offerta, voto, giudizio)
    (1.00, "A", "Ottima: la più conveniente del mercato"),
    (1.10, "B", "Buona: vicina alle migliori"),
    (1.25, "C", "Nella media: si può risparmiare"),
    (1.50, "D", "Cara: conviene cambiare"),
    (float("inf"), "E", "Molto cara: cambia subito"),
]


def valuta(db, offerte, fornitura, oggi=None):
    """Voto della tariffa, quando cambiarla e migliore alternativa di oggi."""
    oggi = oggi or date.today()
    f = db["forniture"][fornitura]
    c = confronto(db, offerte, fornitura)
    att = c["attuale"]
    alternative = [r for r in c["righe"] if not r["attuale"] and not r["incompleta"]]
    migliore = alternative[0] if alternative else None
    rapporto = att["costo_annuo"] / migliore["costo_annuo"] if migliore else 1
    voto, giudizio = next((v, g) for lim, v, g in RATING if rapporto <= lim)
    risparmio = att["costo_annuo"] - migliore["costo_annuo"] if migliore else 0

    sc = f.get("scadenza_condizioni")
    scaduta = bool(sc) and _d(sc) <= oggi
    decidi_entro = (_d(sc) - timedelta(days=ANTICIPO_CAMBIO)) if sc else None
    penale = (f.get("oneri_recesso") or "").lower() not in ("", "no", "non previsti")

    if scaduta:
        quando, urgenza = "Adesso", "alta"
        azione = (f"Condizioni scadute il {_it(sc)}: il prezzo cambia. Recupera la lettera di rinnovo e "
                  "ricalcola il confronto; se il nuovo prezzo supera il mercato, cambia subito.")
        provvisorio = True
    elif risparmio >= SOGLIA_RISPARMIO and not penale:
        quando, urgenza = "Adesso", "media"
        azione = (f"Puoi cambiare subito: risparmi circa {risparmio:.0f} €/anno e non ci sono penali di recesso.")
        provvisorio = False
    elif decidi_entro:
        quando, urgenza = _it(decidi_entro.isoformat()), "bassa"
        extra = (f" Oggi il risparmio sarebbe di {risparmio:.0f} €/anno, sotto la soglia di {SOGLIA_RISPARMIO} €."
                 if risparmio > 0 else " Oggi resta la più conveniente.")
        azione = (f"Condizioni bloccate fino al {_it(sc)}. Rifai il confronto entro il {_it(decidi_entro.isoformat())} "
                  f"({ANTICIPO_CAMBIO} giorni prima) per avere il tempo di cambiare." + extra)
        provvisorio = False
    else:
        quando, urgenza, provvisorio = "—", "bassa", False
        azione = "Scadenza delle condizioni non nota: controlla la bolletta."
    return {
        "voto": voto, "giudizio": giudizio, "rapporto": rapporto, "provvisorio": provvisorio,
        "costo_attuale": att["costo_annuo"], "migliore": migliore, "risparmio": risparmio,
        "scadenza": sc, "decidi_entro": decidi_entro.isoformat() if decidi_entro else None,
        "quando": quando, "urgenza": urgenza, "azione": azione, "penale": penale,
        "confronto": c,
    }


def _it(iso):
    return _d(iso).strftime("%d/%m/%Y")
