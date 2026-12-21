"""Conexión y ciclo de vida de SQLite para POS_Abarrotes."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from core import config
from core.migraciones import VERSION_ACTUAL, ejecutar_migraciones, obtener_version
from core.respaldos import crear_respaldo


def _ruta_bd() -> Path:
    ruta = Path(config.DB_PATH)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    return ruta


@contextmanager
def conectar():
    """Abre, confirma o revierte y cierra automáticamente la conexión de SQLite."""
    conexion = sqlite3.connect(_ruta_bd())
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.execute("PRAGMA journal_mode = WAL")
    try:
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def inicializar_bd() -> int:
    """Inicializa y migra la base de datos. Respalda antes si va a migrar."""
    ruta = _ruta_bd()
    if ruta.exists() and ruta.stat().st_size > 0:
        with closing(sqlite3.connect(ruta)) as conn_check:
            version_actual = obtener_version(conn_check)
        if version_actual < VERSION_ACTUAL:
            crear_respaldo(ruta_origen=ruta, motivo=f"pre_v{VERSION_ACTUAL}")

    with conectar() as conexion:
        return ejecutar_migraciones(conexion)
