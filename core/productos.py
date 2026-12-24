"""Gestión del catálogo de productos."""

from decimal import Decimal

from core.cantidades import a_cantidad, a_milesimas, parse_cantidad
from core.db import conectar
from core.dinero import a_centavos, a_pesos, parse_pesos
from core.errores import ProductoDuplicado, ProductoNoEncontrado


def _fila_a_producto(fila) -> dict | None:
    """Convierte una fila SQLite al diccionario de producto con precios y stock Decimal."""
    if fila is None:
        return None
    return {
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "precio_compra": a_pesos(fila["precio_compra"]),
        "precio_venta": a_pesos(fila["precio_venta"]),
        "stock": a_cantidad(fila["stock"]),
        "a_granel": bool(fila["a_granel"]),
        "activo": bool(fila["activo"]),
    }


def _validar_producto(codigo, nombre, precio_compra, precio_venta, stock, a_granel: bool = False):
    codigo = str(codigo).strip()
    nombre = str(nombre).strip()
    if not codigo:
        raise ValueError("El código de barras no puede estar vacío.")
    if not nombre:
        raise ValueError("El nombre del producto no puede estar vacío.")

    compra = parse_pesos(precio_compra)
    venta = parse_pesos(precio_venta)
    existencia = parse_cantidad(stock)
    granel = bool(a_granel)

    if compra < Decimal("0.00") or venta < Decimal("0.00") or existencia < Decimal("0.000"):
        raise ValueError("Los precios y el stock no pueden ser negativos.")
    if not granel and a_milesimas(existencia) % 1000 != 0:
        raise ValueError("El stock debe ser un número entero para productos que no son a granel.")
    return codigo, nombre, compra, venta, existencia, granel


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


def agregar_producto(
    codigo,
    nombre,
    precio_compra,
    precio_venta,
    stock,
    a_granel: bool = False,
) -> dict:
    codigo, nombre, compra, venta, existencia, granel = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock, a_granel
    )
    compra_centavos = a_centavos(compra)
    venta_centavos = a_centavos(venta)
    stock_milesimas = a_milesimas(existencia)
    granel_int = 1 if granel else 0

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
                SET nombre = ?, precio_compra = ?, precio_venta = ?,
                    stock = ?, a_granel = ?, activo = 1
                WHERE codigo = ?
                """,
                (nombre, compra_centavos, venta_centavos, stock_milesimas, granel_int, codigo),
            )
        else:
            conexion.execute(
                """
                INSERT INTO productos (
                    codigo, nombre, precio_compra, precio_venta, stock, a_granel, activo
                )
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (codigo, nombre, compra_centavos, venta_centavos, stock_milesimas, granel_int),
            )

    return {
        "codigo": codigo,
        "nombre": nombre,
        "precio_compra": compra,
        "precio_venta": venta,
        "stock": existencia,
        "a_granel": granel,
        "activo": True,
    }


def actualizar_producto(
    codigo,
    nombre,
    precio_compra,
    precio_venta,
    stock,
    a_granel: bool = False,
) -> bool:
    codigo, nombre, compra, venta, existencia, granel = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock, a_granel
    )
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            UPDATE productos
            SET nombre = ?, precio_compra = ?, precio_venta = ?, stock = ?, a_granel = ?
            WHERE codigo = ? AND activo = 1
            """,
            (
                nombre,
                a_centavos(compra),
                a_centavos(venta),
                a_milesimas(existencia),
                1 if granel else 0,
                codigo,
            ),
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
