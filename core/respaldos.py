"""Respaldos automáticos de SQLite usando Connection.backup()."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from core import config


def limpiar_respaldos_antiguos(
    carpeta: Path | None = None,
    max_respaldos: int | None = None,
) -> None:
    """Conserva únicamente los respaldos más recientes."""
    destino = Path(carpeta) if carpeta is not None else Path(config.RESPALDOS_DIR)
    limite = config.MAX_RESPALDOS if max_respaldos is None else max_respaldos
    if not destino.exists() or limite <= 0:
        return
    archivos = sorted(
        destino.glob("pos_respaldo_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for archivo in archivos[limite:]:
        archivo.unlink(missing_ok=True)


def crear_respaldo(
    ruta_origen: Path | str | None = None,
    carpeta_destino: Path | str | None = None,
    motivo: str = "auto",
) -> Path | None:
    """Crea una copia consistente de la base de datos y devuelve su ruta."""
    origen = Path(ruta_origen) if ruta_origen is not None else Path(config.DB_PATH)
    if not origen.exists() or origen.stat().st_size == 0:
        return None

    destino_dir = (
        Path(carpeta_destino) if carpeta_destino is not None else Path(config.RESPALDOS_DIR)
    )
    destino_dir.mkdir(parents=True, exist_ok=True)

    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    ruta_respaldo = destino_dir / f"pos_respaldo_{motivo}_{marca}.db"

    with closing(sqlite3.connect(origen)) as conn_origen:
        with closing(sqlite3.connect(ruta_respaldo)) as conn_destino:
            conn_origen.backup(conn_destino)

    limpiar_respaldos_antiguos(destino_dir)
    return ruta_respaldo
