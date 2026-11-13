import datetime as dt
import math
from pathlib import Path

from src.quiniela.historico_notas_prensa import cruzar, parsear_nota


FIXTURES = Path(__file__).parent / "fixtures/quiniela"


def test_parsea_notas_reales_y_bote():
    bote = parsear_nota((FIXTURES / "nota_real_11_10_26.txt").read_text(encoding="utf-8"))
    assert bote["fecha"] == "2026-10-11"
    assert bote["jornada"] == 12
    assert bote["bote_pleno15"] is True
    assert math.isnan(bote["premio_unitario_pleno15_eur"])
    assert bote["signos"].split() == ["X", "2", "1", "X", "1", "1", "X", "X", "1", "1", "1", "1", "2", "1"]

    veintiseis = parsear_nota((FIXTURES / "nota_real_01_11_26.txt").read_text(encoding="utf-8"))
    assert veintiseis["acertantes_pleno15"] == 26
    assert veintiseis["fecha"] == "2026-11-01"

    uno = parsear_nota((FIXTURES / "nota_real_08_11_26.txt").read_text(encoding="utf-8"))
    assert uno["acertantes_pleno15"] == 1
    assert uno["fecha"] == "2026-11-08"
    assert uno["temporada"] == "2026-2027"


def test_cruce_sintetico_en_fecha_espanola():
    nota = {"fecha": "2024-08-18", "recaudacion_eur": 100.0}
    for cat in ("14", "13", "12", "11", "10"):
        nota[f"acertantes_{cat}"] = 2
        nota[f"premio_unitario_{cat}_eur"] = 10.0
    terceros = [{
        "date": "18 de Agosto de 2024", "revenue_eur": "100.00", "bets": "133.333333",
        **{f"winners{c}": "2" for c in ("14", "13", "12", "11", "10")},
        **{f"prize{c}_eur": "10" for c in ("14", "13", "12", "11", "10")},
    }]
    discrepancias, informe = cruzar([nota], terceros)
    assert discrepancias == []
    assert "Pleno al 15" in informe
    assert "Sorteos comparables: 1" in informe


def test_pleno_al_15_con_cero_o_mas_de_dos_goles():
    """Regresión: un Pleno como '10' o '0M' hizo fallar el barrido (IndexError) al tratarse como signo."""
    base = (FIXTURES / "nota_real_11_10_26.txt").read_text(encoding="utf-8")
    assert "- 10 -" in base
    for pleno in ("10", "0M", "2M"):
        assert parsear_nota(base.replace("- 10 -", f"- {pleno} -"))["pleno15_signo"] == pleno


def test_temporada_partida_en_dos_lineas():
    """Notas reales de 2024/25 con 'temporada 2024-' / '2025' en líneas distintas o 'La Quiniela' intercalado."""
    a = parsear_nota((FIXTURES / "nota_real_28_08_24.txt").read_text(encoding="utf-8"))
    assert (a["jornada"], a["temporada"], a["acertantes_14"]) == (3, "2024-2025", 0)
    b = parsear_nota((FIXTURES / "nota_real_16_02_25.txt").read_text(encoding="utf-8"))
    assert (b["jornada"], b["temporada"], b["pleno15_signo"]) == (43, "2024-2025", "10")
