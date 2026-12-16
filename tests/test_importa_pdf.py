"""Parser PDF su testo sintetico con lo stesso layout di pdftotext -layout (nessun dato personale)."""
import pytest

from bollette import importa_pdf

ACEA = """
        IL MIO CONTO
  Totale da pagare                                    Scadenza
  46,74 €
                                                      28/12/2026
   Data di emissione                                  08/12/2026
                                                       Consumo annuo aggiornato

                                                       635 kWh
   Numero fattura elettronica valido ai fini fiscali    900000000001
   Periodo di fatturazione                     01/11/2026 - 30/11/2026
   Consumo fatturato nel periodo di fatturazione       137 kWh     01/01/2026 - 30/11/2026
       di cui spesa per vendita energia elettrica      1 mese      12,000000 €/mese    12,00 €
    Nome offerta                                       Acea Energia Fix
    Data scadenza condizioni economiche                31/10/2027
    Oneri di recesso anticipato                        Non previsti
    CDISPD                        Nov26          €/kWh          0,014642
    Corrispettivo per il consumo  Nov26          €/kWh          0,103000
                                                 TOTALE DA PAGARE               46,74 €
Acea Energia S.p.A.
"""

ENI = """
Periodo di fatturazione: dal 01/10/2026 al 30/11/2026
Fattura elettronica numero 1000000001 valida ai fini fiscali - Data di emissione 02/12/2026
Totale da pagare entro il 29/12/2026
30 Smc
(di cui stimati 26 Smc)
In un anno hai consumato 207 Smc (dal 01/12/2025 al
Nome offerta: Fixa Time Gas Smart
Validità condizioni economiche: dal 01/12/2025 al 01/12/2026
Oneri di recesso: no
         Corrispettivo Gas                         Sconto Domiciliazione


         0,43672876 €/smc                            -0,02183644 €/smc
Commercializzazione e vendita - parte fissa     tipo prezzo   prezzo     quantità
   DAL 01/10/2026 AL 31/10/2026                 €/pdr/mese    6,00000000  1   6,00 ORD
Consumo fatturato                                                     30
Totale da pagare per questa bolletta                                  56,98 €
Eni Plenitude SpA
"""


def test_acea():
    b, t = importa_pdf.acea(ACEA)
    assert b["importo"] == 46.74 and b["consumo"] == 137
    assert (b["periodo_da"], b["periodo_a"], b["scadenza"]) == ("2026-11-01", "2026-11-30", "2026-12-28")
    assert t["prezzo_unitario"] == pytest.approx(0.117642)  # corrispettivo + CDISPD
    assert t["quota_fissa_mese"] == 12.0 and t["scadenza_condizioni"] == "2027-10-31"
    # 635 kWh in 334 giorni riportati a 12 mesi; non deve usare il periodo della bolletta
    assert t["consumo_annuo_bolletta"] == round(635 / 334 * 365)
    assert t["oneri_recesso"].strip() == "Non previsti"


def test_eni():
    b, t = importa_pdf.eni(ENI)
    assert b["importo"] == 56.98 and b["consumo"] == 30 and b["consumo_stimato"] == 26
    assert (b["periodo_da"], b["periodo_a"]) == ("2026-10-01", "2026-11-30")
    assert t["prezzo_unitario"] == pytest.approx(0.43672876 - 0.02183644)  # sconto domiciliazione incluso
    assert t["quota_fissa_mese"] == 6.0 and t["scadenza_condizioni"] == "2026-12-01"
    assert t["consumo_annuo_bolletta"] == 207 and t["oneri_recesso"] == "no"


def test_testo_pdf_rifiuta_file_non_pdf(tmp_path):
    f = tmp_path / "x.pdf"
    f.write_bytes(b"non sono un pdf")
    with pytest.raises(ValueError):
        importa_pdf.testo_pdf(f)
