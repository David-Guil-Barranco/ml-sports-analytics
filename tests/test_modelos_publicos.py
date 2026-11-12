from src.quiniela.recolector_modelos_publicos import (
    adaptador_besoccer, adaptador_forebet, adaptador_opta, robots_permite,
)


def test_adaptadores_probabilidades_html_sintetico():
    html = '<div data-local="Local" data-visitante="Visitante" data-p1="0.5" data-px="0.25" data-p2="0.25"></div>'
    for adaptador, fuente in ((adaptador_opta, "opta"), (adaptador_besoccer, "besoccer"), (adaptador_forebet, "forebet")):
        r = adaptador(html, "https://ejemplo.invalid/partido")
        assert r == [{"fuente": fuente, "partido": "Local - Visitante", "p1": .5, "pX": .25, "p2": .25, "url": "https://ejemplo.invalid/partido"}]


def test_forebet_marcador_sintetico():
    html = '<div data-local="Local" data-visitante="Visitante" data-marcador="2 - 1"></div>'
    assert adaptador_forebet(html, "https://ejemplo.invalid") == [
        {"fuente": "forebet", "partido": "Local - Visitante", "marcador": "2-1", "url": "https://ejemplo.invalid"}
    ]


def test_adaptadores_rechazan_probabilidades_invalidas():
    html = '<div data-local="A" data-visitante="B" data-p1="0.9" data-px="0.9" data-p2="0.9"></div>'
    assert adaptador_opta(html, "https://ejemplo.invalid") == []


def test_robots_deniega_si_no_puede_verificar(monkeypatch):
    def fallo(*args, **kwargs):
        raise OSError("sin red")
    monkeypatch.setattr("src.quiniela.recolector_modelos_publicos.urlopen", fallo)
    assert robots_permite("https://ejemplo.invalid/x") is False
