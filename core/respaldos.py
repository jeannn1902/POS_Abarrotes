"""Respaldos automáticos de SQLite usando Connection.backup()."""

import sqlite3
from datetime import datetime
from pathlib import Path

from core.config import DB_PATH, MAX_RESPALDOS, RESPALDOS_DIR


def limpiar_respaldos_antiguos(
    carpeta: Path = RESPALDOS_DIR, max_respaldos: int = MAX_RESPALDOS
) -> None:
    """Conserva únicamente los respaldos más recientes."""
    if not carpeta.exists() or max_respaldos <= 0:
        return
    archivos = sorted(
        carpeta.glob("pos_respaldo_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for archivo in archivos[max_respaldos:]:
        archivo.unlink(missing_ok=True)


def crear_respaldo(
    ruta_origen: Path | str | None = None,
    carpeta_destino: Path | str | None = None,
    motivo: str = "auto",
) -> Path | None:
    """Crea una copia consistente de la base de datos y devuelve su ruta."""
    origen = Path(ruta_origen) if ruta_origen is not None else Path(DB_PATH)
    if not origen.exists() or origen.stat().st_size == 0:
        return None

    destino_dir = Path(carpeta_destino) if carpeta_destino is not None else Path(RESPALDOS_DIR)
    destino_dir.mkdir(parents=True, exist_ok=True)

    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    ruta_respaldo = destino_dir / f"pos_respaldo_{motivo}_{marca}.db"

    with sqlite3.connect(origen) as conn_origen:
        with sqlite3.connect(ruta_respaldo) as conn_destino:
            conn_origen.backup(conn_destino)

    limpiar_respaldos_antiguos(destino_dir)
    return ruta_respaldo
