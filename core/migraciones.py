"""Migraciones incrementales del esquema SQLite mediante PRAGMA user_version."""

import sqlite3

VERSION_ACTUAL = 8


def obtener_version(conexion: sqlite3.Connection) -> int:
    """Devuelve la versión actual del esquema de la base de datos."""
    fila = conexion.execute("PRAGMA user_version").fetchone()
    return int(fila[0]) if fila else 0


def _columnas_tabla(conexion: sqlite3.Connection, tabla: str) -> set[str]:
    filas = conexion.execute(f"PRAGMA table_info({tabla})").fetchall()
    return {str(fila[1]) for fila in filas}


def _migracion_v1(conexion: sqlite3.Connection) -> None:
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


def _migracion_v2(conexion: sqlite3.Connection) -> None:
    if "activo" not in _columnas_tabla(conexion, "productos"):
        conexion.execute(
            "ALTER TABLE productos ADD COLUMN activo INTEGER NOT NULL DEFAULT 1"
        )

    if "costo_unitario" not in _columnas_tabla(conexion, "detalle_venta"):
        conexion.execute(
            "ALTER TABLE detalle_venta ADD COLUMN costo_unitario INTEGER NOT NULL DEFAULT 0"
        )

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL,
            cantidad INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            motivo TEXT NOT NULL DEFAULT '',
            fecha TEXT NOT NULL,
            stock_resultante INTEGER NOT NULL,
            FOREIGN KEY (codigo) REFERENCES productos(codigo)
        )
    """)
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_movimientos_codigo
        ON movimientos_inventario(codigo)
    """)
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_movimientos_fecha
        ON movimientos_inventario(fecha)
    """)


def _migracion_v3(conexion: sqlite3.Connection) -> None:
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS turnos_caja (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_apertura TEXT NOT NULL,
            fondo_inicial INTEGER NOT NULL CHECK (fondo_inicial >= 0),
            fecha_cierre TEXT,
            total_ventas INTEGER NOT NULL DEFAULT 0 CHECK (total_ventas >= 0),
            num_tickets INTEGER NOT NULL DEFAULT 0 CHECK (num_tickets >= 0),
            efectivo_esperado INTEGER,
            efectivo_contado INTEGER,
            diferencia INTEGER,
            notas TEXT NOT NULL DEFAULT '',
            estado TEXT NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'cerrado'))
        )
    """)
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_turnos_caja_estado
        ON turnos_caja(estado)
    """)


def _migracion_v4(conexion: sqlite3.Connection) -> None:
    if "turno_id" not in _columnas_tabla(conexion, "ventas"):
        conexion.execute(
            "ALTER TABLE ventas ADD COLUMN turno_id INTEGER REFERENCES turnos_caja(id)"
        )
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_ventas_turno_id
        ON ventas(turno_id)
    """)


def _migracion_v5(conexion: sqlite3.Connection) -> None:
    columnas = _columnas_tabla(conexion, "ventas")
    if "estado" not in columnas:
        conexion.execute(
            "ALTER TABLE ventas ADD COLUMN estado TEXT NOT NULL DEFAULT 'activa' "
            "CHECK (estado IN ('activa', 'cancelada'))"
        )
    if "fecha_cancelacion" not in columnas:
        conexion.execute(
            "ALTER TABLE ventas ADD COLUMN fecha_cancelacion TEXT"
        )
    if "motivo_cancelacion" not in columnas:
        conexion.execute(
            "ALTER TABLE ventas ADD COLUMN motivo_cancelacion TEXT NOT NULL DEFAULT ''"
        )
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_ventas_estado
        ON ventas(estado)
    """)


def _migracion_v6(conexion: sqlite3.Connection) -> None:
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_caja (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'salida')),
            monto INTEGER NOT NULL CHECK (monto > 0),
            motivo TEXT NOT NULL DEFAULT '',
            fecha TEXT NOT NULL,
            FOREIGN KEY (turno_id) REFERENCES turnos_caja(id) ON DELETE CASCADE
        )
    """)
    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_movimientos_caja_turno_id
        ON movimientos_caja(turno_id)
    """)


def _migracion_v7(conexion: sqlite3.Connection) -> None:
    if "a_granel" not in _columnas_tabla(conexion, "productos"):
        conexion.execute(
            "ALTER TABLE productos ADD COLUMN a_granel INTEGER NOT NULL DEFAULT 0 "
            "CHECK (a_granel IN (0, 1))"
        )

    conexion.execute("UPDATE productos SET stock = stock * 1000")
    conexion.execute("UPDATE detalle_venta SET cantidad = cantidad * 1000")
    conexion.execute(
        "UPDATE movimientos_inventario "
        "SET cantidad = cantidad * 1000, stock_resultante = stock_resultante * 1000"
    )


def _migracion_v8(conexion: sqlite3.Connection) -> None:
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS departamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE COLLATE NOCASE,
            activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
        )
    """)

    columnas = _columnas_tabla(conexion, "productos")
    if "departamento_id" not in columnas:
        conexion.execute(
            "ALTER TABLE productos ADD COLUMN departamento_id INTEGER "
            "REFERENCES departamentos(id) ON DELETE SET NULL"
        )
    if "precio_mayoreo" not in columnas:
        conexion.execute(
            "ALTER TABLE productos ADD COLUMN precio_mayoreo INTEGER NOT NULL DEFAULT 0 "
            "CHECK (precio_mayoreo >= 0)"
        )
    if "stock_minimo" not in columnas:
        conexion.execute(
            "ALTER TABLE productos ADD COLUMN stock_minimo INTEGER NOT NULL DEFAULT 5000 "
            "CHECK (stock_minimo >= 0)"
        )

    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_productos_departamento_id
        ON productos(departamento_id)
    """)


MIGRACIONES = [
    (1, _migracion_v1),
    (2, _migracion_v2),
    (3, _migracion_v3),
    (4, _migracion_v4),
    (5, _migracion_v5),
    (6, _migracion_v6),
    (7, _migracion_v7),
    (8, _migracion_v8),
]


def ejecutar_migraciones(conexion: sqlite3.Connection) -> int:
    """Aplica todas las migraciones pendientes de forma atómica y devuelve la versión final."""
    version = obtener_version(conexion)
    for version_objetivo, funcion in MIGRACIONES:
        if version < version_objetivo:
            if conexion.in_transaction:
                nombre_sp = f"migracion_v{version_objetivo}"
                conexion.execute(f"SAVEPOINT {nombre_sp}")
                try:
                    funcion(conexion)
                    conexion.execute(f"PRAGMA user_version = {version_objetivo}")
                except Exception:
                    conexion.execute(f"ROLLBACK TO SAVEPOINT {nombre_sp}")
                    conexion.execute(f"RELEASE SAVEPOINT {nombre_sp}")
                    raise
                conexion.execute(f"RELEASE SAVEPOINT {nombre_sp}")
            else:
                with conexion:
                    funcion(conexion)
                    conexion.execute(f"PRAGMA user_version = {version_objetivo}")
            version = version_objetivo
    return version
