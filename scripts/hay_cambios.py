"""¿El data.json recién exportado difiere del que está publicado?

Uso (en el workflow, después de exportar):
    python scripts/hay_cambios.py site/data/data.json URL_DEL_DATA_JSON_PUBLICADO

Imprime `cambio=true|false` (formato de $GITHUB_OUTPUT). Ignora
`meta.generated_at`, que cambia en cada export. Ante cualquier duda (el
publicado no existe, no se puede bajar, JSON roto) dice `true`: es mejor
publicar de más que dejar el sitio desactualizado.
"""
import json
import sys
import urllib.request


def sin_timestamp(d):
    d = json.loads(json.dumps(d))
    d.get("meta", {}).pop("generated_at", None)
    return d


def hay_cambios(nuevo, publicado):
    """`publicado` puede ser None (no hay versión publicada)."""
    return publicado is None or sin_timestamp(nuevo) != sin_timestamp(publicado)


def main(ruta_nuevo, url_publicado):
    with open(ruta_nuevo, encoding="utf-8") as f:
        nuevo = json.load(f)
    try:
        with urllib.request.urlopen(url_publicado, timeout=30) as r:
            publicado = json.load(r)
    except Exception as e:  # sin red, 404, JSON roto: publicar igual
        print(f"No se pudo leer lo publicado ({e}); se publica.", file=sys.stderr)
        publicado = None
    print(f"cambio={'true' if hay_cambios(nuevo, publicado) else 'false'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
