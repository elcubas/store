#!/usr/bin/env python3
"""Convierte a WebP las imágenes de img/, actualiza item-info.json y borra los originales.

Necesita cwebp.exe junto a este script (dwebp.exe no sirve: solo convierte DESDE WebP).

  python convertir_webp.py              solo muestra qué haría
  python convertir_webp.py --ejecutar   convierte y borra los originales
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
IMG = BASE / "img"
CALIDAD = "90"
SOPORTADOS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
OTROS = {".gif", ".bmp", ".heic", ".avif", ".jfif"}  # se avisan, no se tocan


def main():
    real = "--ejecutar" in sys.argv[1:]
    local = BASE / "cwebp.exe"
    cwebp = str(local) if local.is_file() else shutil.which("cwebp")
    if not cwebp:
        sys.exit("Falta cwebp.exe: cópialo junto a este script (carpeta bin de libwebp).")
    if not IMG.is_dir():
        sys.exit("No existe la carpeta img junto al script.")

    hechas, fallos = {}, []  # hechas: ruta original -> ruta webp
    destinos = set()
    for origen in sorted(IMG.rglob("*")):
        ext = origen.suffix.lower()
        if not origen.is_file() or ext not in SOPORTADOS | OTROS:
            continue
        destino = origen.with_suffix(".webp")
        if ext in OTROS:
            fallos.append((origen, "formato que cwebp no convierte"))
        elif destino.exists() or str(destino).lower() in destinos:
            fallos.append((origen, f"ya existe {destino.name}, revísalo a mano"))
        else:
            destinos.add(str(destino).lower())
            if real:
                r = subprocess.run([cwebp, "-quiet", "-q", CALIDAD, str(origen), "-o", str(destino)])
                if r.returncode != 0 or not destino.is_file() or destino.stat().st_size == 0:
                    destino.unlink(missing_ok=True)
                    fallos.append((origen, "error al convertir"))
                    continue
            hechas[origen] = destino
            print(("Convertida: " if real else "Se convertiría: ") + str(origen.relative_to(BASE)))

    if real and hechas:
        # primero se actualizan las rutas y al final se borran los originales
        datos = BASE / "item-info.json"
        if datos.is_file():
            texto = datos.read_bytes().decode("utf-8")
            nuevas = {o.relative_to(BASE).as_posix().lower(): d.relative_to(BASE).as_posix()
                      for o, d in hechas.items()}
            copia = BASE / "item-info.json.bak"
            if not copia.exists():
                shutil.copy2(datos, copia)
            texto = re.sub(r'("(?:img|textImg)"\s*:\s*")([^"]*)(")',
                           lambda m: m[1] + nuevas.get(m[2].lower(), m[2]) + m[3], texto)
            datos.write_bytes(texto.encode("utf-8"))
        for origen in hechas:
            origen.unlink()

    for ruta, motivo in fallos:
        print(f"Sin cambios: {ruta.relative_to(BASE)} ({motivo})")
    print(f"\nTotal: {len(hechas)} imágenes" + ("" if real else ". Para hacerlo usa --ejecutar"))


if __name__ == "__main__":
    main()
