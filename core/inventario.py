"""Movimientos y bitácora de inventario."""

from datetime import datetime

from core.db import conectar
from core.errores import ProductoNoEncontrado, StockInsuficiente
from core.productos import _fila_a_producto


def registrar_movimiento_en_conexion(
    conexion,
    codigo: str,
    cantidad: int,
    tipo: str,
    motivo: str = "",
) -> dict:
    """Actualiza stock y deja registro en movimientos_inventario dentro de una transacción."""
    codigo = str(codigo).strip()
    delta = int(cantidad)

    fila = conexion.execute(
        "SELECT * FROM productos WHERE codigo = ? AND activo = 1",
        (codigo,),
    ).fetchone()
    if fila is None:
        raise ProductoNoEncontrado(f"Producto '{codigo}' no encontrado.")

    nuevo_stock = int(fila["stock"]) + delta
    if nuevo_stock < 0:
        raise StockInsuficiente(
            f"No hay suficiente stock disponible para '{fila['nombre']}'. "
            f"Disponible: {fila['stock']}."
        )

    conexion.execute(
        "UPDATE productos SET stock = ? WHERE codigo = ?",
        (nuevo_stock, codigo),
    )
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conexion.execute(
        """
        INSERT INTO movimientos_inventario (codigo, cantidad, tipo, motivo, fecha, stock_resultante)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (codigo, delta, str(tipo).strip(), str(motivo).strip(), fecha, nuevo_stock),
    )
    actualizado = conexion.execute(
        "SELECT * FROM productos WHERE codigo = ?",
        (codigo,),
    ).fetchone()
    return _fila_a_producto(actualizado)


def registrar_movimiento(
    codigo: str,
    cantidad: int,
    tipo: str = "ajuste",
    motivo: str = "",
) -> dict:
    """Registra una entrada, salida o ajuste manual con bitácora."""
    with conectar() as conexion:
        return registrar_movimiento_en_conexion(conexion, codigo, cantidad, tipo, motivo)


def actualizar_stock(codigo: str, cantidad: int) -> dict:
    """Wrapper compatible: infiere el tipo según el signo de la cantidad."""
    delta = int(cantidad)
    tipo = "entrada" if delta >= 0 else "salida"
    return registrar_movimiento(codigo, delta, tipo=tipo, motivo="Ajuste manual")


def listar_movimientos(codigo: str | None = None, limite: int = 100) -> list[dict]:
    """Devuelve la bitácora de movimientos más recientes."""
    sql = "SELECT * FROM movimientos_inventario"
    params: list = []
    if codigo:
        sql += " WHERE codigo = ?"
        params.append(str(codigo).strip())
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(int(limite))

    with conectar() as conexion:
        filas = conexion.execute(sql, params).fetchall()
    return [dict(fila) for fila in filas]
