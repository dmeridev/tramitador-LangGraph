from tramitador.evaluar import CASOS, decision_del_grafo, leer, resumir


def test_distingue_errores_prudentes_y_peligrosos():
    base = {"tokens": 100}
    r = resumir(
        [
            {"id": "a", "esperado": "tramitable", "decision": "tramitable", **base},
            {"id": "b", "esperado": "tramitable", "decision": "dudoso", **base},
            {"id": "c", "esperado": "dudoso", "decision": "no_tramitable", **base},
        ]
    )
    assert r["aciertos"] == 1
    assert r["errores_peligrosos"] == ["c"]


def test_los_casos_son_validos_y_unicos():
    casos = leer(CASOS)
    assert len({c["id"] for c in casos}) == len(casos) == 24
    validas = {"tramitable", "no_tramitable", "dudoso", "pedir_datos"}
    assert {c["esperado"] for c in casos} == validas


def test_lee_la_decision_de_cada_pausa():
    class Pausa:
        def __init__(self, value):
            self.value = value

    datos = Pausa({"tipo": "pedir_datos", "pendientes": ["la fecha del siniestro"]})
    assert decision_del_grafo({"__interrupt__": [datos]})[0] == "pedir_datos"
