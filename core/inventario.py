"""Movimientos y bitácora de inventario."""

from datetime import datetime

from core.cantidades import a_cantidad, a_milesimas, formatear_cantidad, parse_cantidad
from core.db import conectar
from core.errores import ProductoNoEncontrado, StockInsuficiente
from core.productos import _fila_a_producto


def registrar_movimiento_en_conexion(
    conexion,
    codigo: str,
    cantidad,
    tipo: str,
    motivo: str = "",
) -> dict:
    """Actualiza stock y deja registro en movimientos_inventario dentro de una transacción."""
    codigo = str(codigo).strip()
    delta_milesimas = a_milesimas(cantidad)

    fila = conexion.execute(
        "SELECT * FROM productos WHERE codigo = ? AND activo = 1",
        (codigo,),
    ).fetchone()
    if fila is None:
        raise ProductoNoEncontrado(f"Producto '{codigo}' no encontrado.")

    if not bool(fila["a_granel"]) and delta_milesimas % 1000 != 0:
        raise ValueError(
            f"El producto '{fila['nombre']}' no se vende a granel; la cantidad debe ser entera."
        )

    nuevo_stock_milesimas = int(fila["stock"]) + delta_milesimas
    if nuevo_stock_milesimas < 0:
        disponible = formatear_cantidad(a_cantidad(fila["stock"]))
        raise StockInsuficiente(
            f"No hay suficiente stock disponible para '{fila['nombre']}'. "
            f"Disponible: {disponible}."
        )

    conexion.execute(
        "UPDATE productos SET stock = ? WHERE codigo = ?",
        (nuevo_stock_milesimas, codigo),
    )
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conexion.execute(
        """
        INSERT INTO movimientos_inventario (codigo, cantidad, tipo, motivo, fecha, stock_resultante)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (codigo, delta_milesimas, str(tipo).strip(), str(motivo).strip(), fecha, nuevo_stock_milesimas),  # noqa: E501
    )
    actualizado = conexion.execute(
        "SELECT * FROM productos WHERE codigo = ?",
        (codigo,),
    ).fetchone()
    return _fila_a_producto(actualizado)


def registrar_movimiento(
    codigo: str,
    cantidad,
    tipo: str = "ajuste",
    motivo: str = "",
) -> dict:
    """Registra una entrada, salida o ajuste manual con bitácora."""
    with conectar() as conexion:
        return registrar_movimiento_en_conexion(conexion, codigo, cantidad, tipo, motivo)


def actualizar_stock(codigo: str, cantidad) -> dict:
    """Wrapper compatible: infiere el tipo según el signo de la cantidad."""
    delta = parse_cantidad(cantidad)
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

    resultados: list[dict] = []
    for fila in filas:
        item = dict(fila)
        item["cantidad"] = a_cantidad(item["cantidad"])
        item["stock_resultante"] = a_cantidad(item["stock_resultante"])
        resultados.append(item)
    return resultados
