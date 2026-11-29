"""Lee input/Fichas_patrimonio_Alcala.xlsx y genera fichas.js para la web.

Uso: python build.py   (volver a ejecutarlo cada vez que cambie el Excel o se añadan fotos a img/)
"""
import json
from pathlib import Path

import openpyxl
from PIL import Image, ImageOps

ROOT = Path(__file__).parent
EXCEL = ROOT / "input" / "Fichas_patrimonio_Alcala.xlsx"
FOTOS_SRC = ROOT / "input" / "Fotos"  # "NN_nombre.ext": NN = fila de la hoja Fotografías
OUT = ROOT / "fichas.js"
IMG_DIR = ROOT / "img"
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")
IMG_WIDTH = 1200  # la caja es 4:3 y ~400 px en móvil; 1200 cubre pantallas retina

NOMBRE, ESTADO, ID = "Nombre para la app", "Estado en el PDF", "ID ficha"


def rows(ws):
    it = ws.iter_rows(values_only=True)
    headers = next(it)
    for r in it:
        if any(v not in (None, "") for v in r):
            # columnas sin cabecera (R–W) se descartan
            yield {h: v for h, v in zip(headers, r) if h}


def clean(v):
    return str(v).strip() if v not in (None, "") else ""


def find_image(ficha_id):
    for ext in IMG_EXTS:
        p = IMG_DIR / f"{ficha_id}{ext}"
        if p.exists():
            return p.relative_to(ROOT).as_posix()
    return None


def optimize_photos(foto_rows: list[dict]) -> None:
    """Copia input/Fotos/NN_*.ext a img/<ID>.jpg reducida. Si dos fotos van a la misma ficha, gana la primera."""
    IMG_DIR.mkdir(exist_ok=True)
    done = set()
    for src in sorted(FOTOS_SRC.iterdir()):
        num = src.name.split("_", 1)[0]
        if src.suffix.lower() not in IMG_EXTS or not num.isdigit():
            print(f"  ignorada (sin número de fila): {src.name}")
            continue
        n = int(num)
        assert 1 <= n <= len(foto_rows), f"{src.name}: no existe la fila {n} en Fotografías"
        fid = clean(foto_rows[n - 1]["ID ficha"])
        if fid in done:
            print(f"  {src.name}: {fid} ya tiene foto, se omite")
            continue
        img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        if img.width > IMG_WIDTH:
            img = img.resize((IMG_WIDTH, round(img.height * IMG_WIDTH / img.width)), Image.LANCZOS)
        img.save(IMG_DIR / f"{fid}.jpg", "JPEG", quality=82, optimize=True, progressive=True)
        done.add(fid)


def build():
    wb = openpyxl.load_workbook(EXCEL, read_only=True)
    foto_rows = list(rows(wb["Fotografías"]))
    fotos = {}
    for r in foto_rows:
        fotos.setdefault(clean(r["ID ficha"]), r)
    if FOTOS_SRC.exists():
        optimize_photos(foto_rows)
    fichas = []
    for r in rows(wb["Fichas"]):
        fid = clean(r[ID])
        foto = fotos.get(fid, {})
        credito = ", ".join(x for x in (clean(foto.get("Autor o crédito")), clean(foto.get("Licencia"))) if x)
        fichas.append({
            "id": fid,
            "nombre": clean(r[NOMBRE]),
            "estado": clean(r[ESTADO]),
            "imagen": find_image(fid),
            "credito": credito,
            "campos": [[k, clean(v)] for k, v in r.items() if k not in (NOMBRE, ESTADO, ID) and clean(v)],
        })

    ids = [f["id"] for f in fichas]
    assert all(ids), "Hay fichas sin 'ID ficha'"
    assert len(ids) == len(set(ids)), "Hay 'ID ficha' repetidos"
    assert all(f["nombre"] and f["estado"] for f in fichas), "Falta nombre o estado en alguna ficha"

    OUT.write_text("window.FICHAS = " + json.dumps(fichas, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    sin_foto = [f["id"] for f in fichas if not f["imagen"]]
    print(f"{len(fichas)} fichas -> {OUT.name}. Sin imagen en img/: {len(sin_foto)}")


if __name__ == "__main__":
    build()
