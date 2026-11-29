"""Renderiza 16 vistas previas fieles desde el PowerPoint del propio repositorio.

Salida: 16 JPEG navegables en GitHub, un mosaico e índice técnico JSON.
No modifica el PPTX, el DOCX ni requiere despliegue cloud.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "fase3" / "portfolio"
SOURCE = HERE / "Presentacion_Proyecto_FaseIII.pptx"
PREVIEW = HERE / "preview"
COUNT = 16

LABELS = [
    "Presentación",
    "Problema de negocio",
    "Alcance y objetivo",
    "Método de evaluación",
    "Calidad del modelo",
    "Arquitectura",
    "MLOps y GitOps",
    "Dos versiones reales",
    "Rollback de modelo",
    "Monitoreo",
    "FinOps",
    "Fairness operacional",
    "Impacto económico",
    "Riesgos y adopción",
    "Conclusiones",
    "Fuentes técnicas",
]

def sha256(file: Path) -> str:
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def locate_font(size=18, bold=False):
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(font, size) if Path(font).exists() else ImageFont.load_default()

def render_pptx() -> list[Path]:
    if not SOURCE.exists():
        raise FileNotFoundError(f"No se encuentra el archivo original: {SOURCE}")
    slide_count = len(Presentation(SOURCE).slides)
    if slide_count != COUNT:
        raise RuntimeError(f"Se esperaban {COUNT} diapositivas; hay {slide_count}")
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for old in PREVIEW.glob("slide-*.jpg"):
        old.unlink()
    with tempfile.TemporaryDirectory(prefix="f3-portfolio-") as temp_name:
        temp = Path(temp_name)
        profile = temp / "libreoffice-profile"
        cmd = [
            "libreoffice",
            "-env:UserInstallation=" + profile.as_uri(),
            "--headless",
            "--convert-to", "pdf",
            "--outdir", str(temp),
            str(SOURCE),
        ]
        subprocess.run(cmd, check=True, timeout=150)
        pdf = temp / (SOURCE.stem + ".pdf")
        if not pdf.is_file() or pdf.stat().st_size < 10000:
            raise RuntimeError("No se generó PDF intermedio para renderizar diapositivas")
        prefix = temp / "slide"
        subprocess.run([
            "pdftoppm", "-jpeg", "-r", "110",
            "-jpegopt", "quality=85,optimize=y",
            str(pdf), str(prefix),
        ], check=True, timeout=150)
        rendered = sorted(temp.glob("slide-*.jpg"))
        if len(rendered) != COUNT:
            raise RuntimeError(f"Falló el renderizado: {len(rendered)} páginas, esperadas {COUNT}")
        paths = []
        for index, source in enumerate(rendered, 1):
            with Image.open(source) as im:
                rgb = im.convert("RGB")
                if rgb.width < 1000 or rgb.height < 500:
                    raise RuntimeError(f"Render de baja resolución: lámina {index}")
                rgb.thumbnail((1400, 790), Image.Resampling.LANCZOS)
                dest = PREVIEW / f"slide-{index:02d}.jpg"
                rgb.save(dest, "JPEG", quality=85, optimize=True, progressive=True)
                paths.append(dest)
        return paths

def draw_overview(paths: list[Path]):
    columns = 4
    thumb_w, thumb_h, gap = 344, 194, 18
    caption_h, margin, head_h = 47, 27, 84
    rows = (len(paths) + columns - 1) // columns
    width = 2 * margin + columns * thumb_w + (columns - 1) * gap
    height = head_h + margin + rows * (thumb_h + caption_h) + (rows - 1) * gap + margin
    board = Image.new("RGB", (width, height), "#f1f4f8")
    draw = ImageDraw.Draw(board)
    title_font = locate_font(28, bold=True)
    label_font = locate_font(16, bold=True)
    draw.text((margin, 20), "Portafolio técnico-estratégico | 16 diapositivas", fill="#17324d", font=title_font)
    draw.text((margin, 55), "Predictive Maintenance AI · Fase III", fill="#527184", font=locate_font(16))
    for j, p in enumerate(paths):
        x = margin + (j % columns) * (thumb_w + gap)
        y = head_h + (j // columns) * (thumb_h + caption_h + gap)
        draw.rounded_rectangle((x - 2, y - 2, x + thumb_w + 2, y + thumb_h + caption_h + 4),
                               radius=8, fill="#ffffff", outline="#cfdae4", width=1)
        with Image.open(p) as im:
            thumb = ImageOps.fit(im.convert("RGB"), (thumb_w, thumb_h), method=Image.Resampling.LANCZOS)
            board.paste(thumb, (x, y))
        draw.text((x + 6, y + thumb_h + 11), f"{j+1:02d}. {LABELS[j]}", fill="#19334b", font=label_font)
    board.save(PREVIEW / "vista-general-16.jpg", "JPEG", quality=87, optimize=True, progressive=True)

def main():
    images = render_pptx()
    draw_overview(images)
    manifest = {
        "source": "fase3/portfolio/Presentacion_Proyecto_FaseIII.pptx",
        "source_sha256": sha256(SOURCE),
        "slide_count": COUNT,
        "method": "LibreOffice PPTX to PDF; Poppler to JPEG; Pillow gallery",
        "preview_only": True,
        "slides": [
            {
                "number": i,
                "title": LABELS[i - 1],
                "image": f"fase3/portfolio/preview/slide-{i:02d}.jpg",
                "sha256": sha256(path),
            }
            for i, path in enumerate(images, 1)
        ],
        "overview": "fase3/portfolio/preview/vista-general-16.jpg",
    }
    (PREVIEW / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert len(list(PREVIEW.glob("slide-*.jpg"))) == COUNT
    assert (PREVIEW / "vista-general-16.jpg").stat().st_size > 100000
    print("Portfolio rendered and verified:", COUNT, "slides; source SHA", manifest["source_sha256"])

if __name__ == "__main__":
    main()
