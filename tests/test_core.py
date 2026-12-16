from datetime import date

import pytest

from bollette import core

OGGI = date(2026, 12, 16)


def test_costo_annuo_vendita():
    assert core.costo_annuo_vendita(0.1, 10, 1000) == pytest.approx(220)
    assert core.costo_annuo_vendita(None, 10, 1000) is None


def test_costo_mensile_normalizza_a_30_giorni(db):
    gas = db["bollette"][1]  # 61 giorni
    assert core.costo_mensile(gas) == pytest.approx(56.98 / 61 * 30)


def test_luce_aggiunge_dispacciamento_e_indice(db, offerte):
    c = core.confronto(db, offerte, "luce", oggi=OGGI)
    per_nome = {r["fornitore"]: r for r in c["righe"]}
    assert per_nome["Basso fisso"]["prezzo_confronto"] == pytest.approx(0.158 + 0.0146)
    assert per_nome["Indicizzata"]["prezzo_confronto"] == pytest.approx(0.25 + 0.008 + 0.0146)
    # la tariffa attuale ha già il dispacciamento in bolletta: non va aggiunto
    assert c["attuale"]["prezzo_confronto"] == pytest.approx(0.12)


def test_migliore_esclude_avvisi_indicizzate_e_incomplete(db, offerte):
    c = core.confronto(db, offerte, "luce", oggi=OGGI)
    assert c["righe"][0]["fornitore"] == "Con avviso"  # la più economica in classifica...
    assert c["migliore"]["fornitore"] == "Basso fisso"  # ...ma non è la "migliore affidabile"
    g = core.confronto(db, offerte, "gas", oggi=OGGI)
    assert g["migliore"]["fornitore"] == "Gas fisso"
    assert g["righe"][-1]["incompleta"]


def test_condizioni_scadute_usano_stima_rinnovo(db, offerte):
    c = core.confronto(db, offerte, "gas", oggi=OGGI)
    assert c["attuale"]["stimato"]
    assert c["attuale"]["prezzo_confronto"] == 0.72
    v = core.valuta(db, offerte, "gas", oggi=OGGI)
    assert v["scaduta"] and v["provvisorio"] and v["quando"] == "Adesso" and v["urgenza"] == "alta"
    assert "lettera di rinnovo" in v["azione"]


def test_prima_della_scadenza_si_usa_il_prezzo_vecchio(db, offerte):
    v = core.valuta(db, offerte, "gas", oggi=date(2026, 11, 1))
    assert not v["scaduta"] and not v["confronto"]["attuale"]["stimato"]
    assert v["voto"] == "A"  # 0,40 €/Smc batte il mercato
    assert v["quando"] == "02/10/2026"  # 60 giorni prima del 01/12


def test_luce_sotto_soglia_non_consiglia_il_cambio(db, offerte):
    v = core.valuta(db, offerte, "luce", oggi=OGGI)
    assert 0 < v["risparmio"] < core.SOGLIA_RISPARMIO
    assert v["quando"] == "01/09/2027" and v["urgenza"] == "bassa"


def test_cambio_subito_se_risparmio_alto_e_senza_penali(db, offerte):
    db["forniture"]["luce"]["quota_fissa_mese"] = 20.0
    v = core.valuta(db, offerte, "luce", oggi=OGGI)
    assert v["risparmio"] >= core.SOGLIA_RISPARMIO and v["quando"] == "Adesso"
    db["forniture"]["luce"]["oneri_recesso"] = "50 euro"
    assert core.valuta(db, offerte, "luce", oggi=OGGI)["quando"] != "Adesso"


@pytest.mark.parametrize("rapporto,voto", [(0.9, "A"), (1.05, "B"), (1.2, "C"), (1.4, "D"), (2.0, "E")])
def test_scala_rating(rapporto, voto):
    assert next(v for lim, v, _ in core.RATING if rapporto <= lim) == voto


def test_sensibilita_cambia_esito_coi_consumi(db, offerte):
    s = {x["consumo"]: x for x in core.sensibilita(db, offerte, "luce", [500, 3000])}
    assert s[500]["risparmio"] > 0  # consumi bassi: vince la quota fissa più bassa
    assert s[3000]["risparmio"] < 0  # consumi alti: vince il prezzo al kWh più basso


def test_ultime_bollette_prende_la_piu_recente(db):
    db["bollette"].append(dict(db["bollette"][0], id="l0", periodo_da="2026-10-01", periodo_a="2026-10-31"))
    assert core.ultime_bollette(db)["luce"]["id"] == "l1"


def test_avviso_condizioni():
    assert "scadute" in core.avviso_condizioni({"scadenza_condizioni": "2026-12-01"}, OGGI)
    assert "in scadenza" in core.avviso_condizioni({"scadenza_condizioni": "2027-01-10"}, OGGI)
    assert core.avviso_condizioni({"scadenza_condizioni": "2027-10-31"}, OGGI) is None
