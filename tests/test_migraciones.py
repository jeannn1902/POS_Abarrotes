import sqlite3

from core.db import conectar
from core.migraciones import VERSION_ACTUAL, obtener_version


def test_esquema_actualizado_a_v4():
    with conectar() as conn:
        assert obtener_version(conn) == VERSION_ACTUAL
        tablas = {
            fila[0]
            for fila in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert "movimientos_inventario" in tablas

        cols_prod = {fila[1] for fila in conn.execute("PRAGMA table_info(productos)").fetchall()}
        assert "activo" in cols_prod

        cols_det = {fila[1] for fila in conn.execute("PRAGMA table_info(detalle_venta)").fetchall()}
        assert "costo_unitario" in cols_det

        cols_ventas = {fila[1] for fila in conn.execute("PRAGMA table_info(ventas)").fetchall()}
        assert "turno_id" in cols_ventas


def test_migracion_idempotente(bd_temporal):
    with sqlite3.connect(bd_temporal) as conn:
        assert obtener_version(conn) == VERSION_ACTUAL
