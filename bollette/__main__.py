"""Monitor bollette.

  python -m bollette report              riepilogo spese + confronto mercato
  python -m bollette html [file]         genera la dashboard HTML (default: dashboard.html)
  python -m bollette importa-pdf FILE.pdf [FILE.pdf ...]   (Acea luce, Eni gas)
  python -m bollette importa FILE --fornitore acea|eni|fiora [--importo 46.74]
"""
import argparse
import sys

from . import core, dashboard, importa, importa_pdf

NOMI = {"luce": "Luce", "gas": "Gas", "acqua": "Acqua"}


def eur(x):
    return "n.d." if x is None else f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def cmd_report(_):
    db, off = core.load(core.BOLLETTE_FILE), core.load(core.OFFERTE_FILE)
    ultime = core.ultime_bollette(db)
    print("ULTIME BOLLETTE")
    tot = 0
    for k in ("luce", "gas", "acqua"):
        b = ultime.get(k)
        if not b:
            print(f"  {NOMI[k]:6} nessuna bolletta")
            continue
        m = core.costo_mensile(b)
        tot += m
        print(f"  {NOMI[k]:6} {b['fornitore']:22} {b['periodo_da']} → {b['periodo_a']}  "
              f"{eur(b['importo']):>10}  {b['consumo']:g} {b['unita']:4} (~{eur(m)}/mese)")
    print(f"  Totale medio mensile (ultimo periodo): {eur(tot)}\n")

    for k in ("luce", "gas"):
        c = core.confronto(db, off, k)
        print(f"CONFRONTO {NOMI[k].upper()}  consumo annuo {c['consumo_annuo']} {c['unita']}  "
              f"(prezzi del {off['aggiornato']}, solo componente vendita)")
        for r in c["righe"]:
            mark = "→" if r["attuale"] else " "
            rs = r["risparmio_annuo"]
            rs_s = "" if r["attuale"] else "quota fissa ignota" if r["incompleta"] else "" if rs is None else (f"risparmi {eur(rs)}" if rs > 0 else f"spendi {eur(-rs)} in più")
            pf = f"{r['prezzo_confronto']:.4f} €/{c['unita']}" if r["prezzo_confronto"] is not None else "n.d."
            if r["indicizzata"]:
                pf = "~" + pf
            if r.get("avviso"):
                rs_s += f"  [{r['avviso']}]"
            print(f" {mark} {r['fornitore'][:14]:14} {r['offerta'][:34]:34} {pf:>16}  "
                  f"fisso {eur(r['quota_fissa_mese']):>8}/mese  {eur(r['costo_annuo']):>10}/anno  {rs_s}")
        v = core.valuta(db, off, k)
        mb = v["migliore"]
        print(f"  RATING {v['voto']}{' (provvisorio)' if v['provvisorio'] else ''} – {v['giudizio']}")
        print(f"  Quando cambiare: {v['quando']} – {v['azione']}")
        if mb:
            print(f"  Migliore alternativa affidabile oggi (prezzo fisso, dati verificabili): {mb['fornitore']} – {mb['offerta']} ({eur(mb['costo_annuo'])}/anno)")
        unit = c["unita"]
        passi = [500, 700, 1000, 1500, 2000] if k == "luce" else [150, 207, 300, 500]
        print("  Sensibilità ai consumi (costo annuo vendita: attuale → migliore alternativa affidabile):")
        for x in core.sensibilita(db, off, k, passi):
            esito = (f"cambia → {x['migliore']['fornitore']}, risparmi {eur(x['risparmio'])}" if x["risparmio"] > 0
                     else "resta: l'attuale costa meno")
            print(f"    {x['consumo']:>5} {unit}: attuale {eur(x['attuale']):>10} · migliore alternativa "
                  f"{eur(x['migliore']['costo_annuo']):>10} · {esito}")
        print()
        avviso = core.avviso_condizioni(db["forniture"][k])
        if avviso:
            print("  ! " + avviso + "\n")


def cmd_html(a):
    out = dashboard.genera(a.file)
    print(f"Dashboard scritta in {out}")


def cmd_importa(a):
    with open(a.file, encoding="utf-8", errors="ignore") as f:
        html = f.read()
    b = importa.PARSER[a.fornitore](html)
    if a.importo is not None:
        b["importo"] = a.importo
    if b.get("importo") is None:
        sys.exit("Importo non presente nella pagina: passalo con --importo")
    b.pop("offerta", None)
    b["id"] = f"{a.fornitore}-{b.get('numero') or b['periodo_a']}"
    db = core.load(core.BOLLETTE_FILE)
    if any(x["id"] == b["id"] for x in db["bollette"]):
        print(f"Bolletta {b['id']} già presente.")
        return
    db["bollette"].append(b)
    core.save(core.BOLLETTE_FILE, db)
    print(f"Importata: {b}")


def cmd_importa_pdf(a):
    db = core.load(core.BOLLETTE_FILE)
    for path in a.files:
        b, tariffa = importa_pdf.estrai(path)
        b["id"] = f"{b['fornitore'].split()[0].lower()}-{b['numero']}"
        b["fonte"] = "PDF bolletta"
        old = next((x for x in db["bollette"] if x["id"] == b["id"]), None)
        if old:
            old.update({k: v for k, v in b.items() if k not in ("dettaglio",)})
            print(f"Aggiornata: {b['id']}")
        else:
            db["bollette"].append(b)
            print(f"Importata: {b['id']}  {b['periodo_da']} → {b['periodo_a']}  {eur(b['importo'])}")
        f = db["forniture"][b["fornitura"]]
        f["offerta"] = tariffa["offerta"]
        f["prezzo_unitario"] = tariffa["prezzo_unitario"]
        f["quota_fissa_mese"] = tariffa["quota_fissa_mese"]
        f["scadenza_condizioni"] = tariffa["scadenza_condizioni"]
        if tariffa.get("oneri_recesso"):
            f["oneri_recesso"] = tariffa["oneri_recesso"].strip()
        f["prezzo_nota"] = f"Dal box offerta della bolletta {b['numero']} (sconti inclusi)."
        if tariffa.get("consumo_annuo_bolletta"):
            f["consumo_annuo_stimato"] = tariffa["consumo_annuo_bolletta"]
            f["consumo_annuo_nota"] = tariffa.get("consumo_annuo_nota", "")
    core.save(core.BOLLETTE_FILE, db)


def main(argv=None):
    p = argparse.ArgumentParser(prog="bollette")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("report").set_defaults(f=cmd_report)
    h = sub.add_parser("html")
    h.add_argument("file", nargs="?", default=str(core.ROOT / "dashboard.html"))
    h.set_defaults(f=cmd_html)
    ip = sub.add_parser("importa-pdf")
    ip.add_argument("files", nargs="+")
    ip.set_defaults(f=cmd_importa_pdf)
    i = sub.add_parser("importa")
    i.add_argument("file")
    i.add_argument("--fornitore", choices=sorted(importa.PARSER), required=True)
    i.add_argument("--importo", type=float)
    i.set_defaults(f=cmd_importa)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
