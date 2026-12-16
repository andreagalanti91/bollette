"""Dashboard HTML statica, mobile first, tema scuro "liquid glass" (stile del progetto radar)."""
from html import escape

from . import core

NOMI = {"luce": "Luce", "gas": "Gas", "acqua": "Acqua"}
ICONE = {
    "luce": '<path d="M13 2 4.5 13.5H11L10 22l8.5-11.5H12L13 2Z"/>',
    "gas": '<path d="M12 22c4 0 7-2.8 7-6.8 0-3.9-3-6.4-4.4-9.7-.4 2-1.5 3.3-2.6 3.9C11.5 6.8 10.4 4 8.7 2 9 6.5 5 9.6 5 15.2 5 19.2 8 22 12 22Z"/>',
    "acqua": '<path d="M12 2.5S5.5 9.6 5.5 14.4a6.5 6.5 0 0 0 13 0C18.5 9.6 12 2.5 12 2.5Z"/>',
}


def eur(x, dec=2):
    if x is None:
        return "n.d."
    return f"{x:,.{dec}f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def it(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[0:4]}" if iso else "—"


def _p(x):
    return "n.d." if x is None else f"{x:.4f}".replace(".", ",")


def icona(k):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONE[k]}</svg>'


def _hero(ultime, val):
    tot = sum(core.costo_mensile(b) for b in ultime.values())
    da_fare = [v for v in val.values() if v["quando"] == "Adesso"]
    risp = sum(max(v["risparmio"], 0) for v in da_fare)
    stima = any(v["provvisorio"] for v in da_fare)
    azioni = len(da_fare)
    return f"""<section class="glass hero">
  <div class="lbl">spesa media mensile</div>
  <div class="hnum">{eur(tot)}</div>
  <div class="sub">luce, gas e acqua · ultimi periodi fatturati</div>
  <div class="chips">
    <span class="chip {'warn' if azioni else 'ok'}">{azioni} {'azione' if azioni == 1 else 'azioni'} da fare</span>
    <span class="chip">risparmio con le azioni: {eur(risp, 0)}/anno{' (stima)' if stima else ''}</span>
  </div>
</section>"""


def _alternativa(f, v):
    mb = v["migliore"]
    if not mb:
        return ""
    diff = v["risparmio"]
    segno = f'<b class="pos">−{eur(diff, 0)}/anno</b>' if diff > 0 else f'<b class="neg">+{eur(-diff, 0)}/anno</b>'
    avviso = f'<div class="note warn">{escape(mb["avviso"])}</div>' if mb.get("avviso") else ""
    return f"""<div class="alt">
  <div class="lbl">migliore alternativa oggi (prezzo fisso, dati verificabili)</div>
  <div class="row"><span translate="no">{escape(mb['fornitore'])} · {escape(mb['offerta'])}</span>{segno}</div>
  <div class="meta">{'~' if mb.get('indicizzata') else ''}{_p(mb['prezzo_confronto'])} €/{f['unita']} · fisso {eur(mb['quota_fissa_mese'])}/mese · {eur(mb['costo_annuo'], 0)}/anno</div>{avviso}
</div>"""


def _rating_card(k, f, b, v):
    prov = '<span class="prov">provvisorio</span>' if v["provvisorio"] else ""
    return f"""<article class="glass card">
  <header class="ch">
    <span class="ico {k}">{icona(k)}</span>
    <div class="ct"><div class="lbl">{NOMI[k]}</div><h2 class="cn" translate="no">{escape(f['fornitore'])}</h2><div class="meta" translate="no">{escape(f['offerta'])}</div></div>
    <div class="grade g{v['voto']}" role="img" aria-label="Voto {v['voto']}: {escape(v['giudizio'])}">{v['voto']}</div>
  </header>
  <div class="judg">{escape(v['giudizio'])} {prov}</div>
  <div class="tiles">
    <div class="tile"><div class="lbl">ultima bolletta</div><div class="tv">{eur(b['importo'])}</div><div class="meta">{it(b['periodo_da'])} → {it(b['periodo_a'])}</div></div>
    <div class="tile"><div class="lbl">{'prezzo attuale (stima rinnovo)' if v['confronto']['attuale'].get('stimato') else 'prezzo attuale'}</div><div class="tv">{_p(v['confronto']['attuale']['prezzo_confronto'])}</div><div class="meta">€/{f['unita']} + {eur(v['confronto']['attuale']['quota_fissa_mese'])}/mese</div></div>
    <div class="tile"><div class="lbl">costo annuo vendita</div><div class="tv">{eur(v['costo_attuale'], 0)}</div><div class="meta">{f['consumo_annuo_stimato']:g} {f['unita']}/anno</div></div>
    <div class="tile"><div class="lbl">condizioni fino al</div><div class="tv {'neg' if v['provvisorio'] else ''}">{it(v['scadenza'])}</div><div class="meta">recesso: {escape(f.get('oneri_recesso') or 'n.d.')}</div></div>
  </div>
  <div class="when u-{v['urgenza']}">
    <div class="lbl">quando cambiare</div>
    <div class="wq">{escape(v['quando'])}</div>
    <p>{escape(v['azione'])}</p>
  </div>
  {_alternativa(f, v)}
  {_sensibilita(k, f, v.get('sens', []))}
</article>"""


def _acqua(f, b):
    if not b:
        return ""
    return f"""<article class="glass card">
  <header class="ch">
    <span class="ico acqua">{icona('acqua')}</span>
    <div class="ct"><div class="lbl">Acqua</div><h2 class="cn" translate="no">{escape(f['fornitore'])}</h2><div class="meta">Gestore unico: solo monitoraggio</div></div>
    <div class="grade gN" role="img" aria-label="Nessun voto: gestore unico">—</div>
  </header>
  <div class="tiles">
    <div class="tile"><div class="lbl">ultima bolletta</div><div class="tv">{eur(b['importo'])}</div><div class="meta">{it(b['periodo_da'])} → {it(b['periodo_a'])}</div></div>
    <div class="tile"><div class="lbl">al mese</div><div class="tv">{eur(core.costo_mensile(b))}</div><div class="meta">{b['consumo']:g} {b['unita']} nel periodo</div></div>
  </div>
</article>"""


def _sensibilita(k, f, sens):
    righe = "".join(
        f"""<div class="sr{' here' if abs(x['consumo'] - f['consumo_annuo_stimato']) < 1 else ''}"><span>{x['consumo']:g} {f['unita']}</span>"""
        + (f"""<span class="pos"><span translate="no">{escape(x['migliore']['fornitore'])}</span> −{eur(x['risparmio'], 0)}</span>""" if x["risparmio"] > 0
           else """<span class="muted">resta</span>""") + "</div>"
        for x in sens)
    return f"""<div class="sens" role="group" aria-label="Convenienza al variare dei consumi"><div class="lbl">se i consumi annui fossero…</div>{righe}</div>"""


def _confronto(k, v):
    c = v["confronto"]
    righe = []
    for r in c["righe"]:
        rs = r["risparmio_annuo"]
        if r["attuale"]:
            d = '<span class="pill">attuale</span>'
        elif r["incompleta"] or rs is None:
            d = '<span class="muted">dati incompleti</span>'
        else:
            d = f'<b class="{"pos" if rs > 0 else "neg"}">{"−" if rs > 0 else "+"}{eur(abs(rs), 0)}</b>'
        fonte = r.get("fonte", "")
        nome = (f'<a href="{escape(fonte)}" target="_blank" rel="noopener noreferrer" translate="no">{escape(r["fornitore"])}</a>'
                if fonte.startswith("http") else escape(r["fornitore"]))
        righe.append(f"""<li class="{'is-cur' if r['attuale'] else ''}">
  <div class="li-main"><div class="li-t">{nome}</div><div class="meta">{escape(r['offerta'].replace(' (ATTUALE)', ''))}</div>
  <div class="meta">{'~' if r['indicizzata'] else ''}{_p(r['prezzo_confronto'])} €/{c['unita']} · fisso {eur(r['quota_fissa_mese'])}/mese</div></div>
  <div class="li-r"><div class="li-v">{eur(r['costo_annuo'], 0)}</div>{d}</div>
</li>""")
    return f"""<section class="glass list">
  <div class="sh"><h3>{NOMI[k]}</h3><span class="meta">costo annuo · {c['consumo_annuo']:g} {c['unita']}</span></div>
  <ul>{''.join(righe)}</ul>
</section>"""


CSS = """
:root{color-scheme:dark;
  --label:#f1f3f7;--label2:#a3aab6;--label3:#8a91a0;
  --line:rgba(255,255,255,.10);--line2:rgba(255,255,255,.18);
  --glass:rgba(22,24,40,.52);--glass2:rgba(255,255,255,.06);
  --tint:#8597ff;--tint-bg:rgba(133,151,255,.16);
  --green:#3fd185;--green-bg:rgba(63,209,133,.14);--red:#ff7b70;--red-bg:rgba(255,123,112,.14);
  --orange:#f5a23a;--orange-bg:rgba(245,162,58,.14);--yellow:#f5d63a;
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","Inter","Segoe UI",system-ui,sans-serif;
  --r-card:26px;--r-tile:16px}
*{box-sizing:border-box}
html{background:#06071a}
body{margin:0;min-height:100vh;color:var(--label);font:400 15px/1.45 var(--font);letter-spacing:-.01em;-webkit-font-smoothing:antialiased;
  -webkit-text-size-adjust:100%;background:#06071a}
body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
  background:radial-gradient(120% 70% at 10% -5%,#2a1f78 0%,transparent 55%),radial-gradient(90% 60% at 100% 40%,#0b2a63 0%,transparent 60%),
  radial-gradient(80% 50% at 0% 100%,#3a1450 0%,transparent 60%)}
b,.hnum,.tv,.li-v{font-variant-numeric:tabular-nums}
main{max-width:1080px;margin:0 auto;padding:0 max(14px,env(safe-area-inset-right)) calc(40px + env(safe-area-inset-bottom)) max(14px,env(safe-area-inset-left))}
.top{position:sticky;top:0;z-index:10;display:flex;align-items:flex-end;justify-content:space-between;
  margin:0 -14px 14px;padding:calc(10px + env(safe-area-inset-top)) 20px 10px;
  background:rgba(8,9,26,.6);-webkit-backdrop-filter:blur(24px) saturate(180%);backdrop-filter:blur(24px) saturate(180%);
  border-bottom:1px solid var(--line)}
.top h1{margin:0;font:700 30px/1.05 var(--font);letter-spacing:-.04em}
@media (min-width:1108px){.top{margin-inline:0;border-radius:0 0 20px 20px;border:1px solid var(--line);border-top:0}}
.top .meta{text-align:right}
.glass{position:relative;background:linear-gradient(180deg,rgba(255,255,255,.09),rgba(255,255,255,.02)),var(--glass);
  -webkit-backdrop-filter:blur(28px) saturate(170%);backdrop-filter:blur(28px) saturate(170%);
  border:1px solid var(--line);border-radius:var(--r-card);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14),inset 0 -1px 0 rgba(255,255,255,.03),0 24px 60px -24px rgba(0,0,0,.7)}
@media (prefers-reduced-transparency:reduce){.glass{background:#15172a;-webkit-backdrop-filter:none;backdrop-filter:none}}
.lbl{font:500 12px/1.2 var(--font);color:var(--label3);letter-spacing:.01em}
.meta{font-size:12.5px;color:var(--label3)}
.muted{color:var(--label3);font-size:12.5px}
.pos{color:var(--green)} .neg{color:var(--red)}
a{color:var(--tint);text-decoration:none;text-underline-offset:3px}
a:hover{text-decoration:underline}
:focus-visible{outline:2px solid var(--tint);outline-offset:2px;border-radius:6px}
html{scroll-padding-top:80px;-webkit-tap-highlight-color:rgba(133,151,255,.18);touch-action:manipulation}
h1,h2,h3{text-wrap:balance}
.hero{padding:22px 22px 20px;margin-bottom:14px}
.hnum{font:700 clamp(40px,12vw,56px)/1.05 var(--font);letter-spacing:-.045em;margin:6px 0 4px}
.sub{color:var(--label2);font-size:13.5px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.chip{padding:7px 12px;border-radius:999px;background:var(--glass2);border:1px solid var(--line);font:500 12.5px/1 var(--font);color:var(--label2)}
.chip.warn{background:var(--orange-bg);color:var(--orange);border-color:transparent}
.chip.ok{background:var(--green-bg);color:var(--green);border-color:transparent}
.grid{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
@media (min-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.grid .card:last-child:nth-child(odd){grid-column:1/-1}}
.card{padding:18px}
.ch{display:flex;align-items:center;gap:12px}
.ct{flex:1;min-width:0}
.cn{font:650 18px/1.2 var(--font);letter-spacing:-.02em;margin:2px 0 0;text-transform:none;color:var(--label)}
.ct .meta{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ico{display:grid;place-items:center;width:42px;height:42px;border-radius:14px;flex:none;border:1px solid var(--line)}
.ico svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linejoin:round}
.ico.sm{width:34px;height:34px;border-radius:11px}.ico.sm svg{width:18px;height:18px}
.ico.luce{color:var(--yellow);background:rgba(245,214,58,.12)}
.ico.gas{color:var(--orange);background:var(--orange-bg)}
.ico.acqua{color:#5fc8ff;background:rgba(95,200,255,.12)}
.grade{width:52px;height:52px;border-radius:18px;display:grid;place-items:center;font:750 28px/1 var(--font);flex:none;
  border:1px solid var(--line2);box-shadow:inset 0 1px 0 rgba(255,255,255,.2)}
.gA{color:var(--green);background:var(--green-bg)}.gB{color:#9be36d;background:rgba(155,227,109,.14)}
.gC{color:var(--yellow);background:rgba(245,214,58,.13)}.gD{color:var(--orange);background:var(--orange-bg)}
.gE{color:var(--red);background:var(--red-bg)}.gN{color:var(--label3);background:var(--glass2)}
.judg{margin:12px 2px 0;color:var(--label2);font-size:13.5px}
.prov{display:inline-block;margin-left:4px;padding:2px 8px;border-radius:999px;background:var(--orange-bg);color:var(--orange);font-size:11.5px;font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:12px;border-radius:var(--r-tile);background:var(--glass2);border:1px solid var(--line);overflow:hidden}
.tile{padding:12px 14px;min-width:0}
.tile:nth-child(odd){border-right:1px solid var(--line)}
.tile:nth-child(n+3){border-top:1px solid var(--line)}
.tv{font:650 19px/1.25 var(--font);letter-spacing:-.025em;margin:3px 0 1px}
.when{margin-top:10px;padding:14px;border-radius:var(--r-tile);border:1px solid var(--line)}
.when.u-alta{background:var(--red-bg);border-color:rgba(255,123,112,.3)}
.when.u-media{background:var(--orange-bg);border-color:rgba(245,162,58,.28)}
.when.u-bassa{background:var(--green-bg);border-color:rgba(63,209,133,.24)}
.wq{font:700 20px/1.2 var(--font);letter-spacing:-.025em;margin:2px 0 4px}
.u-alta .wq{color:var(--red)}.u-media .wq{color:var(--orange)}.u-bassa .wq{color:var(--green)}
.when p{margin:0;color:var(--label2);font-size:13.5px}
.alt{margin-top:10px;padding:14px;border-radius:var(--r-tile);background:var(--tint-bg);border:1px solid rgba(133,151,255,.25)}
.alt .row{display:flex;justify-content:space-between;gap:10px;align-items:baseline;font-weight:600;margin:3px 0 2px}
.alt .row b{white-space:nowrap}
.note{font-size:12px;margin-top:6px}.warn{color:var(--orange)}
h2.sec{font:650 13px/1 var(--font);color:var(--label3);text-transform:uppercase;letter-spacing:.06em;margin:28px 8px 10px}
.list{padding:4px 0;overflow:hidden}
.sh{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:14px 18px 8px}
.sh h3{margin:0;font:650 17px/1.2 var(--font);letter-spacing:-.02em}
ul{list-style:none;margin:0;padding:0}
li{display:flex;align-items:center;gap:12px;padding:12px 18px;border-top:1px solid var(--line)}
li.is-cur{background:rgba(255,255,255,.05)}
.list>ul>li:first-child{border-top:0}
.sh+ul>li:first-child{border-top:1px solid var(--line)}
.li-main{flex:1;min-width:0}.li-t{font-weight:600}
.li-r{text-align:right;flex:none}.li-v{font-weight:650}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;background:var(--tint-bg);color:var(--tint);font-size:11.5px;font-weight:600}
.lists{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
@media (min-width:760px){.lists{grid-template-columns:repeat(2,minmax(0,1fr))}}
.sens{margin-top:10px;padding:12px 14px;border-radius:var(--r-tile);background:var(--glass2);border:1px solid var(--line)}
.sr{display:flex;justify-content:space-between;gap:10px;font-size:13px;padding:5px 0;border-top:1px solid var(--line)}
.sens .lbl+.sr{border-top:0;margin-top:4px}
.sr.here{font-weight:650}.sr.here>span:first-child::after{content:" · tu";color:var(--tint)}
.foot{margin:24px 8px 0;color:var(--label3);font-size:12px;line-height:1.5}
.foot p{margin:6px 0}
"""


def genera(out_path):
    db, off = core.load(core.BOLLETTE_FILE), core.load(core.OFFERTE_FILE)
    ultime = core.ultime_bollette(db)
    val = {k: core.valuta(db, off, k) for k in ("luce", "gas")}
    for k in val:
        cons = db["forniture"][k]["consumo_annuo_stimato"]
        passi = sorted({500, 1000, 1500, 2000, cons}) if k == "luce" else sorted({150, cons, 300, 500})
        val[k]["sens"] = core.sensibilita(db, off, k, passi)
    cards = "".join(_rating_card(k, db["forniture"][k], ultime[k], val[k]) for k in ("luce", "gas") if k in ultime)
    cards += _acqua(db["forniture"]["acqua"], ultime.get("acqua"))
    confronti = "".join(_confronto(k, val[k]) for k in ("luce", "gas"))
    storico = "".join(
        f"""<li><span class="ico sm {b['fornitura']}">{icona(b['fornitura'])}</span>
<div class="li-main"><div class="li-t">{escape(b['fornitore'])}</div><div class="meta">{it(b['periodo_da'])} → {it(b['periodo_a'])} · {b['consumo']:g} {b['unita']}</div></div>
<div class="li-r"><div class="li-v">{eur(b['importo'])}</div><div class="meta">scad. {it(b['scadenza'])}</div></div></li>"""
        for b in sorted(db["bollette"], key=lambda b: b["periodo_a"], reverse=True))
    legenda = " · ".join(f"<b>{v}</b> {escape(g.split(':')[0].lower())}" for _, v, g in core.RATING)

    html = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#06071a"><meta name="color-scheme" content="dark">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<title>Bollette</title>
<style>{CSS}</style></head><body><main>
<header class="top"><h1>Bollette</h1><div class="meta">prezzi di mercato<br>al {it(off['aggiornato'])}</div></header>
{_hero(ultime, val)}
<div class="grid">{cards}</div>
<h2 class="sec">Confronto con il mercato</h2>
<div class="lists">{confronti}</div>
<h2 class="sec">Storico</h2>
<section class="glass list"><ul>{storico}</ul></section>
<div class="foot">
<p><b>Rating</b> = costo annuo attuale ÷ migliore offerta: {legenda}.</p>
<p>{escape(off['nota'])} “Quando cambiare” tiene conto di {core.ANTICIPO_CAMBIO} giorni per completare il cambio e di una soglia di {core.SOGLIA_RISPARMIO} €/anno di risparmio.</p>
</div>
</main></body></html>"""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out_path
