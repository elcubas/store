#!/usr/bin/env python3
"""Borra de img/ las imágenes de productos que no tienen ningún precio.

  python borrar_sin_precio.py            solo muestra qué borraría
  python borrar_sin_precio.py --borrar   borra (no se puede deshacer)
"""
import json
import sys
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
IMG = (BASE / "img").resolve()


def norm(nombre):
    s = unicodedata.normalize("NFD", str(nombre))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.upper().split())


def leer(archivo):
    return json.loads((BASE / archivo).read_text(encoding="utf-8-sig"))


def con_precio(producto):
    return any(float(f.get("price") or 0) > 0 for f in producto.get("format", []))


def main():
    precios = {}
    for p in leer("item-code.json"):
        clave = norm(p["name"])
        precios[clave] = precios.get(clave, False) or con_precio(p)

    borrar, conservar = set(), set()
    for info in leer("item-info.json"):
        rutas = {(BASE / info[k]).resolve() for k in ("img", "textImg") if info.get(k)}
        # si el producto no aparece en item-code.json, no se toca
        (conservar if precios.get(norm(info["nombre"]), True) else borrar).update(rutas)

    # nunca borra una imagen compartida con un producto con precio, ni fuera de img/
    objetivos = sorted(r for r in borrar - conservar if IMG in r.parents and r.is_file())
    real = "--borrar" in sys.argv[1:]
    for ruta in objetivos:
        print(("Borrada: " if real else "Se borraría: ") + str(ruta.relative_to(BASE)))
        if real:
            ruta.unlink()
    print(f"\nTotal: {len(objetivos)} imágenes" + ("" if real else ". Para borrarlas usa --borrar"))


if __name__ == "__main__":
    main()
