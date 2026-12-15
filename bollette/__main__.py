"""Monitor bollette.

  python -m bollette report              riepilogo spese + confronto mercato
  python -m bollette html [file]         genera la dashboard HTML (default: dashboard.html)
  python -m bollette importa FILE --fornitore acea|eni|fiora [--importo 46.74]
"""
import argparse
import sys

from . import core, dashboard, importa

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
            pf = f"{r['prezzo_unitario']:.4f} €/{c['unita']}" if r["prezzo_unitario"] is not None else "n.d."
            print(f" {mark} {r['fornitore'][:14]:14} {r['offerta'][:34]:34} {pf:>15}  "
                  f"fisso {eur(r['quota_fissa_mese']):>8}/mese  {eur(r['costo_annuo']):>10}/anno  {rs_s}")
        best = c["migliore"]
        if best["attuale"]:
            print(f"  ✔ La tariffa attuale resta la più conveniente.\n")
        else:
            print(f"  ★ Migliore: {best['fornitore']} – {best['offerta']} "
                  f"(risparmio stimato {eur(best['risparmio_annuo'])}/anno)\n")
        nota = db["forniture"][k].get("prezzo_nota", "")
        if "ATTENZIONE" in nota:
            print("  ! " + nota[nota.find("ATTENZIONE"):] + "\n")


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


def main(argv=None):
    p = argparse.ArgumentParser(prog="bollette")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("report").set_defaults(f=cmd_report)
    h = sub.add_parser("html")
    h.add_argument("file", nargs="?", default=str(core.ROOT / "dashboard.html"))
    h.set_defaults(f=cmd_html)
    i = sub.add_parser("importa")
    i.add_argument("file")
    i.add_argument("--fornitore", choices=sorted(importa.PARSER), required=True)
    i.add_argument("--importo", type=float)
    i.set_defaults(f=cmd_importa)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
