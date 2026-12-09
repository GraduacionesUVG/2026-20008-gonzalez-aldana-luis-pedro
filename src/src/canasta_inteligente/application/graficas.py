"""Exportacion de figuras de los notebooks a PNG y PDF."""

from pathlib import Path
import re
import unicodedata


def _nombre_seguro(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")[:60] or "grafica"


def guardar_grafica(figura, *carpetas, nombre, raiz=None):
    """Guarda antes de cerrar la figura. Reejecutar actualiza el mismo archivo."""
    raiz = Path(raiz) if raiz is not None else (
        Path(__file__).resolve().parents[3] / "data" / "processed"
        / "cobertura_cba_enigh" / "graficas"
    )
    destino = raiz.joinpath(*(_nombre_seguro(c) for c in carpetas))
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for formato in ("png", "pdf"):
        ruta = destino / f"{_nombre_seguro(nombre)}.{formato}"
        figura.savefig(ruta, dpi=200, bbox_inches="tight", facecolor="white")
        rutas.append(ruta)
    return rutas
