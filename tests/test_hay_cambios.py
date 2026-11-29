from scripts.hay_cambios import hay_cambios

BASE = {"meta": {"generated_at": "2026-01-01T00:00:00+00:00", "counts": {"goles": 1}}, "goles": [1]}


def test_igual_salvo_timestamp_no_hay_cambio():
    nuevo = {**BASE, "meta": {**BASE["meta"], "generated_at": "2026-02-02T00:00:00+00:00"}}
    assert not hay_cambios(nuevo, BASE)


def test_dato_distinto_es_cambio():
    assert hay_cambios({**BASE, "goles": [1, 2]}, BASE)


def test_sin_publicado_es_cambio():
    assert hay_cambios(BASE, None)
