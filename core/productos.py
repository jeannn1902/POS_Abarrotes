"""Gestión del catálogo de productos."""

from decimal import Decimal

from core.db import conectar
from core.dinero import a_centavos, a_pesos, parse_pesos
from core.errores import ProductoDuplicado, ProductoNoEncontrado


def _fila_a_producto(fila) -> dict | None:
    """Convierte una fila SQLite al diccionario de producto con precios Decimal."""
    if fila is None:
        return None
    return {
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "precio_compra": a_pesos(fila["precio_compra"]),
        "precio_venta": a_pesos(fila["precio_venta"]),
        "stock": int(fila["stock"]),
        "activo": bool(fila["activo"]),
    }


def _validar_producto(codigo, nombre, precio_compra, precio_venta, stock):
    codigo = str(codigo).strip()
    nombre = str(nombre).strip()
    if not codigo:
        raise ValueError("El código de barras no puede estar vacío.")
    if not nombre:
        raise ValueError("El nombre del producto no puede estar vacío.")

    compra = parse_pesos(precio_compra)
    venta = parse_pesos(precio_venta)
    try:
        existencia = int(stock)
    except (TypeError, ValueError):
        raise ValueError("El stock debe ser un número entero válido.") from None

    if compra < Decimal("0.00") or venta < Decimal("0.00") or existencia < 0:
        raise ValueError("Los precios y el stock no pueden ser negativos.")
    return codigo, nombre, compra, venta, existencia


def buscar_por_codigo(codigo: str, incluir_inactivos: bool = False) -> dict | None:
    codigo = str(codigo).strip()
    sql = "SELECT * FROM productos WHERE codigo = ?"
    if not incluir_inactivos:
        sql += " AND activo = 1"
    with conectar() as conexion:
        fila = conexion.execute(sql, (codigo,)).fetchone()
    return _fila_a_producto(fila)


def obtener_todos_los_productos(incluir_inactivos: bool = False) -> list[dict]:
    sql = "SELECT * FROM productos"
    if not incluir_inactivos:
        sql += " WHERE activo = 1"
    sql += " ORDER BY nombre"
    with conectar() as conexion:
        filas = conexion.execute(sql).fetchall()
    return [_fila_a_producto(fila) for fila in filas]


def agregar_producto(codigo, nombre, precio_compra, precio_venta, stock) -> dict:
    codigo, nombre, compra, venta, existencia = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock
    )
    compra_centavos = a_centavos(compra)
    venta_centavos = a_centavos(venta)

    with conectar() as conexion:
        existente = conexion.execute(
            "SELECT activo FROM productos WHERE codigo = ?",
            (codigo,),
        ).fetchone()

        if existente is not None:
            if int(existente["activo"]) == 1:
                raise ProductoDuplicado(f"Ya existe un producto con el código '{codigo}'.")
            conexion.execute(
                """
                UPDATE productos
                SET nombre = ?, precio_compra = ?, precio_venta = ?, stock = ?, activo = 1
                WHERE codigo = ?
                """,
                (nombre, compra_centavos, venta_centavos, existencia, codigo),
            )
        else:
            conexion.execute(
                """
                INSERT INTO productos (codigo, nombre, precio_compra, precio_venta, stock, activo)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (codigo, nombre, compra_centavos, venta_centavos, existencia),
            )

    return {
        "codigo": codigo,
        "nombre": nombre,
        "precio_compra": compra,
        "precio_venta": venta,
        "stock": existencia,
        "activo": True,
    }


def actualizar_producto(codigo, nombre, precio_compra, precio_venta, stock) -> bool:
    codigo, nombre, compra, venta, existencia = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock
    )
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            UPDATE productos
            SET nombre = ?, precio_compra = ?, precio_venta = ?, stock = ?
            WHERE codigo = ? AND activo = 1
            """,
            (nombre, a_centavos(compra), a_centavos(venta), existencia, codigo),
        )
        if cursor.rowcount == 0:
            raise ProductoNoEncontrado(f"No se encontró el producto con código '{codigo}'.")
    return True


def eliminar_producto(codigo: str) -> bool:
    """Desactiva el producto (soft delete) para preservar el historial de ventas y movimientos."""
    codigo = str(codigo).strip()
    with conectar() as conexion:
        cursor = conexion.execute(
            "UPDATE productos SET activo = 0 WHERE codigo = ? AND activo = 1",
            (codigo,),
        )
        if cursor.rowcount == 0:
            raise ProductoNoEncontrado("El producto a eliminar no existe.")
    return True
