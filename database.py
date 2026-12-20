# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# ARCHIVO: database.py
# ======================================================================

import os
import sqlite3
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "pos_abarrotes.db")


@contextmanager
def conectar():
    """Abre, confirma o revierte y cierra automáticamente la conexión de SQLite."""
    conexion = sqlite3.connect(DB_PATH)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    try:
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def a_centavos(valor):
    """Convierte un valor en pesos a centavos enteros."""
    try:
        importe = Decimal(str(valor))
        return int((importe * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El importe debe ser numérico.") from None


def a_pesos(centavos):
    """Convierte centavos enteros a Decimal con dos decimales."""
    return (Decimal(int(centavos)) / Decimal(100)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def inicializar_bd():
    """Crea las tablas e índices necesarios si no existen."""
    with conectar() as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                codigo TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                precio_compra INTEGER NOT NULL CHECK (precio_compra >= 0),
                precio_venta INTEGER NOT NULL CHECK (precio_venta >= 0),
                stock INTEGER NOT NULL CHECK (stock >= 0)
            )
        """)
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_venta TEXT NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                total INTEGER NOT NULL CHECK (total >= 0),
                efectivo INTEGER NOT NULL CHECK (efectivo >= 0),
                cambio INTEGER NOT NULL CHECK (cambio >= 0)
            )
        """)
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS detalle_venta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venta_id INTEGER NOT NULL,
                codigo TEXT NOT NULL,
                nombre TEXT NOT NULL,
                cantidad INTEGER NOT NULL CHECK (cantidad >= 0),
                precio_unitario INTEGER NOT NULL CHECK (precio_unitario >= 0),
                subtotal INTEGER NOT NULL CHECK (subtotal >= 0),
                FOREIGN KEY (venta_id) REFERENCES ventas(id) ON DELETE CASCADE
            )
        """)
        conexion.execute("""
            CREATE INDEX IF NOT EXISTS idx_detalle_venta_venta_id
            ON detalle_venta(venta_id)
        """)
        conexion.execute("""
            CREATE INDEX IF NOT EXISTS idx_ventas_fecha
            ON ventas(fecha)
        """)


if __name__ == "__main__":
    inicializar_bd()
    print(f"Base de datos lista en: {DB_PATH}")
