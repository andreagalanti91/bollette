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


def condizioni_scadute(f, oggi=None):
    sc = f.get("scadenza_condizioni")
    return bool(sc) and _d(sc) <= (oggi or date.today())


def prezzo_attuale(f, oggi=None):
    """(prezzo, quota fissa, stimato?): se le condizioni sono scadute usa la stima del rinnovo."""
    if condizioni_scadute(f, oggi) and f.get("prezzo_rinnovo_stimato") is not None:
        return f["prezzo_rinnovo_stimato"], f.get("quota_fissa_rinnovo_stimata", f.get("quota_fissa_mese")), True
    return f.get("prezzo_unitario"), f.get("quota_fissa_mese"), False


def _prezzo_offerta(o, offerte, fornitura):
    """Prezzo confrontabile: indice + spread per le indicizzate; luce + dispacciamento se non incluso."""
    if o.get("indice"):
        p = offerte["indici"][o["indice"]]["valore"] + o["spread"]
    else:
        p = o.get("prezzo_unitario")
    if p is not None and fornitura == "luce" and not o.get("dispacciamento_incluso"):
        p += offerte.get("dispacciamento_luce", 0)
    return p


def confronto(db, offerte, fornitura, consumo=None, oggi=None):
    """Classifica tariffa attuale + offerte di mercato per costo annuo stimato (solo componente vendita)."""
    f = db["forniture"][fornitura]
    consumo = consumo or f["consumo_annuo_stimato"]
    prezzo, quota, stimato = prezzo_attuale(f, oggi)
    righe = [{
        "fornitore": f["fornitore"],
        "offerta": f["offerta"] + (" (ATTUALE, rinnovo stimato)" if stimato else " (ATTUALE)"),
        "prezzo_unitario": prezzo, "prezzo_confronto": prezzo,
        "quota_fissa_mese": quota, "attuale": True, "stimato": stimato,
        "tipo_prezzo": f.get("tipo_prezzo", ""), "fonte": "bolletta",
    }]
    for o in offerte.get(fornitura, []):
        righe.append(dict(o, attuale=False, prezzo_confronto=_prezzo_offerta(o, offerte, fornitura)))
    for r in righe:
        r["costo_annuo"] = costo_annuo_vendita(r["prezzo_confronto"], r["quota_fissa_mese"], consumo)
        r["incompleta"] = r["quota_fissa_mese"] is None
        r["indicizzata"] = bool(r.get("indice"))
    righe.sort(key=lambda r: (r["incompleta"], r["costo_annuo"] is None, r["costo_annuo"] or 0))
    attuale = next(r for r in righe if r["attuale"])
    for r in righe:
        r["risparmio_annuo"] = (
            attuale["costo_annuo"] - r["costo_annuo"]
            if r["costo_annuo"] is not None and attuale["costo_annuo"] is not None else None
        )
    # migliore alternativa "affidabile": prezzo fisso, dati completi, nessun avviso
    affidabili = [r for r in righe if not r["attuale"] and not r["incompleta"]
                  and not r.get("avviso") and not r["indicizzata"]]
    migliore = affidabili[0] if affidabili else attuale
    return {"consumo_annuo": consumo, "unita": f["unita"], "righe": righe,
            "migliore": migliore, "attuale": attuale}


def sensibilita(db, offerte, fornitura, consumi):
    """Per ogni consumo annuo: costo attuale, migliore alternativa affidabile e risparmio."""
    out = []
    for c in consumi:
        cf = confronto(db, offerte, fornitura, consumo=c)
        m = cf["migliore"]
        out.append({"consumo": c, "attuale": cf["attuale"]["costo_annuo"], "migliore": m,
                    "risparmio": cf["attuale"]["costo_annuo"] - m["costo_annuo"]})
    return out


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
        stima = " Il confronto usa una STIMA del nuovo prezzo." if fornitura.get("prezzo_rinnovo_stimato") else ""
        return (f"ATTENZIONE: condizioni economiche scadute il {_it(sc)}: il prezzo è cambiato.{stima} "
                "Inserisci i valori della lettera di rinnovo per un confronto esatto.")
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
    """Voto della tariffa, quando cambiarla e migliore alternativa affidabile di oggi."""
    oggi = oggi or date.today()
    f = db["forniture"][fornitura]
    c = confronto(db, offerte, fornitura, oggi=oggi)
    att, mb = c["attuale"], c["migliore"]
    if mb is att:
        mb = None
    rapporto = att["costo_annuo"] / mb["costo_annuo"] if mb else 1
    voto, giudizio = next((v, g) for lim, v, g in RATING if rapporto <= lim)
    risparmio = att["costo_annuo"] - mb["costo_annuo"] if mb else 0

    sc = f.get("scadenza_condizioni")
    scaduta = condizioni_scadute(f, oggi)
    decidi_entro = (_d(sc) - timedelta(days=ANTICIPO_CAMBIO)) if sc else None
    penale = (f.get("oneri_recesso") or "").lower() not in ("", "no", "non previsti")

    if scaduta:
        quando, urgenza = "Adesso", "alta"
        vecchio = costo_annuo_vendita(f["prezzo_unitario"], f["quota_fissa_mese"], c["consumo_annuo"])
        azione = (f"Condizioni scadute il {_it(sc)}: dal giorno dopo paghi un prezzo nuovo. "
                  f"Prima pagavi circa {vecchio:.0f} €/anno; con il rinnovo stimato circa {att['costo_annuo']:.0f} €/anno. "
                  + (f"Cambiando risparmi circa {risparmio:.0f} €/anno rispetto alla stima." if risparmio > 0 else
                     "Anche col rinnovo stimato resta competitiva.")
                  + (f" MA: se Eni non ti ha mai inviato la lettera di rinnovo, resta il prezzo vecchio (circa {vecchio:.0f} €/anno, "
                     "il più basso sul mercato) e conviene restare. Verifica in Area Personale → Documenti utili o chiedi a Eni "
                     "per iscritto quale prezzo applica dal 01/12." if att.get("stimato") else
                     " Conferma il nuovo prezzo dalla lettera di rinnovo."))
        provvisorio = att.get("stimato", False)
    elif risparmio >= SOGLIA_RISPARMIO and not penale:
        quando, urgenza, provvisorio = "Adesso", "media", False
        azione = f"Puoi cambiare subito: risparmi circa {risparmio:.0f} €/anno e non ci sono penali di recesso."
    elif decidi_entro:
        quando, urgenza, provvisorio = _it(decidi_entro.isoformat()), "bassa", False
        extra = (f" Oggi cambiando risparmieresti {risparmio:.0f} €/anno: sotto la soglia di {SOGLIA_RISPARMIO} €, non vale il cambio."
                 if risparmio > 0 else " Oggi resta la più conveniente.")
        azione = (f"Condizioni bloccate fino al {_it(sc)}. Rifai il confronto entro il {_it(decidi_entro.isoformat())} "
                  f"({ANTICIPO_CAMBIO} giorni prima)." + extra)
    else:
        quando, urgenza, provvisorio = "—", "bassa", False
        azione = "Scadenza delle condizioni non nota: controlla la bolletta."
    return {
        "voto": voto, "giudizio": giudizio, "rapporto": rapporto, "provvisorio": provvisorio,
        "costo_attuale": att["costo_annuo"], "migliore": mb, "risparmio": risparmio,
        "scadenza": sc, "scaduta": scaduta, "decidi_entro": decidi_entro.isoformat() if decidi_entro else None,
        "quando": quando, "urgenza": urgenza, "azione": azione, "penale": penale,
        "confronto": c,
    }


def _it(iso):
    return _d(iso).strftime("%d/%m/%Y")
