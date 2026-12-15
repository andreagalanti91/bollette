"""Genera una dashboard HTML statica (nessuna dipendenza esterna)."""
from html import escape

from . import core

NOMI = {"luce": "Luce", "gas": "Gas", "acqua": "Acqua"}


def eur(x):
    if x is None:
        return "n.d."
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _card(k, b):
    if not b:
        return f'<div class="card"><h3>{NOMI[k]}</h3><p class="muted">Nessuna bolletta</p></div>'
    return f"""<div class="card">
  <div class="kicker">{NOMI[k]} · {escape(b['fornitore'])}</div>
  <div class="big">{eur(b['importo'])}</div>
  <div class="muted">{b['periodo_da']} → {b['periodo_a']} · {b['consumo']:g} {b['unita']}</div>
  <div class="muted">≈ {eur(core.costo_mensile(b))} / mese · scadenza {b['scadenza']}</div>
</div>"""


def _tabella(c, fornitura, nota):
    righe = []
    for r in c["righe"]:
        rs = r["risparmio_annuo"]
        if r["attuale"]:
            rs_s = "—"
        elif rs is None or r["incompleta"]:
            rs_s = "dati incompleti"
        else:
            rs_s = f'<span class="{"pos" if rs > 0 else "neg"}">{"+" if rs > 0 else "−"}{eur(abs(rs))}</span>'
        pf = f"{r['prezzo_unitario']:.4f}".replace(".", ",") if r["prezzo_unitario"] is not None else "n.d."
        fonte = r.get("fonte", "")
        link = f'<a href="{escape(fonte)}">fonte</a>' if fonte.startswith("http") else escape(fonte)
        avviso = f'<div class="warn">{escape(r["avviso"])}</div>' if r.get("avviso") else ""
        cls = ' class="cur"' if r["attuale"] else ""
        righe.append(f"""<tr{cls}><td>{escape(r['fornitore'])}</td><td>{escape(r['offerta'])}{avviso}</td>
<td class="n">{pf}</td><td class="n">{eur(r['quota_fissa_mese'])}</td>
<td class="n">{eur(r['costo_annuo'])}</td><td class="n">{rs_s}</td><td>{link}</td></tr>""")
    best = c["migliore"]
    verdict = ("La tariffa attuale è la più conveniente tra quelle confrontate."
               if best["attuale"] else
               f"Migliore: <b>{escape(best['fornitore'])} – {escape(best['offerta'])}</b>, "
               f"risparmio stimato {eur(best['risparmio_annuo'])}/anno.")
    warn = f'<p class="warn">{escape(nota[nota.find("ATTENZIONE"):])}</p>' if "ATTENZIONE" in nota else ""
    return f"""<section><h2>Confronto {NOMI[fornitura].lower()}</h2>
<p class="muted">Consumo annuo usato: {c['consumo_annuo']} {c['unita']} · costo annuo della sola componente vendita
(energia × consumo + quota fissa × 12).</p>
<p class="verdict">{verdict}</p>{warn}
<table><thead><tr><th>Fornitore</th><th>Offerta</th><th class="n">€/{c['unita']}</th><th class="n">Fisso/mese</th>
<th class="n">Costo annuo</th><th class="n">Risparmio vs attuale</th><th></th></tr></thead>
<tbody>{''.join(righe)}</tbody></table></section>"""


def genera(out_path):
    db, off = core.load(core.BOLLETTE_FILE), core.load(core.OFFERTE_FILE)
    ultime = core.ultime_bollette(db)
    tot = sum(core.costo_mensile(b) for b in ultime.values())
    cards = "".join(_card(k, ultime.get(k)) for k in ("luce", "gas", "acqua"))
    confronti = "".join(
        _tabella(core.confronto(db, off, k), k, db["forniture"][k].get("prezzo_nota", ""))
        for k in ("luce", "gas"))
    storico = "".join(
        f"<tr><td>{NOMI[b['fornitura']]}</td><td>{escape(b['fornitore'])}</td><td>{b['periodo_da']} → {b['periodo_a']}</td>"
        f"<td class='n'>{b['consumo']:g} {b['unita']}</td><td class='n'>{eur(b['importo'])}</td><td>{b['scadenza']}</td></tr>"
        for b in sorted(db["bollette"], key=lambda b: b["periodo_a"], reverse=True))
    html = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Monitor bollette</title>
<style>
:root{{--bg:#f7f7f5;--fg:#1d1d1b;--mut:#6b6b66;--line:#e3e2dd;--acc:#2f6f4f;--neg:#a23b2a;--card:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161615;--fg:#ececea;--mut:#9a9a94;--line:#2c2c2a;--acc:#6fbf94;--neg:#e07a68;--card:#1f1f1d}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:32px 20px 64px}}
h1{{font-size:24px;margin:0 0 4px}} h2{{font-size:18px;margin:0 0 6px}}
.muted{{color:var(--mut);font-size:13px}} .kicker{{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.05em}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:20px 0 8px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.big{{font-size:26px;font-weight:600;font-variant-numeric:tabular-nums;margin:4px 0}}
section{{margin-top:36px}} .verdict{{margin:8px 0}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;font-size:14px}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{font-size:12px;color:var(--mut);font-weight:500}} .n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
tr.cur td{{font-weight:600}} .pos{{color:var(--acc)}} .neg{{color:var(--neg)}}
.warn{{color:var(--neg);font-size:13px}} a{{color:var(--acc)}}
</style></head><body><main>
<h1>Monitor bollette</h1>
<div class="muted">Prezzi di mercato aggiornati al {off['aggiornato']} · spesa media mensile (ultimi periodi): <b>{eur(tot)}</b></div>
<div class="cards">{cards}</div>
{confronti}
<section><h2>Storico bollette</h2>
<table><thead><tr><th>Tipo</th><th>Fornitore</th><th>Periodo</th><th class="n">Consumo</th><th class="n">Importo</th><th>Scadenza</th></tr></thead>
<tbody>{storico}</tbody></table></section>
<p class="muted" style="margin-top:24px">{escape(off['nota'])} L'acqua non è confrontata: gestore unico.</p>
</main></body></html>"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path
