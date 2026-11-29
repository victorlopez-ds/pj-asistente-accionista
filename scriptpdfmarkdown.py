from __future__ import annotations
import argparse
import logging
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from markitdown import MarkItDown

logger = logging.getLogger(__name__)

@dataclass
class ResultadoTransformacion:
    transformados: list[Path]
    omitidos: list[Path]
    fallidos: dict[Path, str]

def _limpiar(texto: str) -> str:
    texto = unicodedata.normalize("NFKC", texto)
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip() + "\n"

def transformar_pdf(pdf: Path, transformador: MarkItDown | None = None) -> str:
    with pdf.open("rb") as f:
        if not f.read(5) == b"%PDF-":
            raise ValueError("este fichero no es un PDF válido")
    transformador = transformador or MarkItDown()
    texto = _limpiar(transformador.convert(str(pdf)).text_content)
    if not texto.strip():
        raise ValueError("este PDF no contiene texto extraíble, puede ser un escaneo")
    return texto

def _listar_pdfs(entrada: Path) -> list[Path]:
    if entrada.is_file():
        return [entrada]
    return sorted(p for p in entrada.rglob("*") if p.suffix.lower() == ".pdf")

def transformar_directorio(entrada: Path, salida: Path, *, force: bool = False) -> ResultadoTransformacion:
    if not entrada.exists():
        raise FileNotFoundError(f"No existe la ruta de entrada: {entrada}")
    base = entrada.parent if entrada.is_file() else entrada
    transformador = MarkItDown()
    resultado = ResultadoTransformacion([], [], {})
    for pdf in _listar_pdfs(entrada):
        destino = (salida / pdf.relative_to(base)).with_suffix(".md")
        if destino.exists() and not force:
            logger.info("Omitido (esto ya existe actualmente): %s", destino)
            resultado.omitidos.append(pdf)
            continue
        try:
            texto = transformar_pdf(pdf, transformador)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(texto, encoding="utf-8")
            logger.info("Ya transformado: %s -> %s", pdf, destino)
            resultado.transformados.append(pdf)
        except Exception as exc:
            logger.error("Error con %s: %s", pdf, exc)
            resultado.fallidos[pdf] = str(exc)
    return resultado

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Transformamos los PDFs a Markdown usando MarkItDown.")
    parser.add_argument("entrada", type=Path, help="Carpeta con PDFs o un PDF")
    parser.add_argument("salida", type=Path, help="La carpeta destino")
    parser.add_argument("--force", action="store_true", help="Retransformar aunque el .md exista")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        r = transformar_directorio(args.entrada, args.salida, force=args.force)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 2
    logger.info(
        "Resumen: %d transformados, %d omitidos, %d con error",
        len(r.transformados), len(r.omitidos), len(r.fallidos),
    )
    return 1 if r.fallidos else 0

if __name__ == "__main__":
    sys.exit(main())
