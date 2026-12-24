"""Gestión del catálogo de productos."""

from decimal import Decimal

from core.cantidades import a_cantidad, a_milesimas, parse_cantidad
from core.config import UMBRAL_STOCK_BAJO
from core.db import conectar
from core.dinero import a_centavos, a_pesos, parse_pesos
from core.errores import ProductoDuplicado, ProductoNoEncontrado


def _fila_a_producto(fila) -> dict | None:
    """Convierte una fila SQLite al diccionario de producto con precios y stock Decimal."""
    if fila is None:
        return None
    dep_id = fila["departamento_id"]
    return {
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "precio_compra": a_pesos(fila["precio_compra"]),
        "precio_venta": a_pesos(fila["precio_venta"]),
        "precio_mayoreo": a_pesos(fila["precio_mayoreo"]),
        "stock": a_cantidad(fila["stock"]),
        "stock_minimo": a_cantidad(fila["stock_minimo"]),
        "departamento_id": int(dep_id) if dep_id is not None else None,
        "a_granel": bool(fila["a_granel"]),
        "activo": bool(fila["activo"]),
    }


def _validar_producto(
    codigo,
    nombre,
    precio_compra,
    precio_venta,
    stock,
    a_granel: bool = False,
    precio_mayoreo=0,
    stock_minimo=UMBRAL_STOCK_BAJO,
    departamento_id: int | None = None,
):
    codigo = str(codigo).strip()
    nombre = str(nombre).strip()
    if not codigo:
        raise ValueError("El código de barras no puede estar vacío.")
    if not nombre:
        raise ValueError("El nombre del producto no puede estar vacío.")

    compra = parse_pesos(precio_compra)
    venta = parse_pesos(precio_venta)
    mayoreo = parse_pesos(precio_mayoreo or 0)
    existencia = parse_cantidad(stock)
    minimo = parse_cantidad(UMBRAL_STOCK_BAJO if stock_minimo is None else stock_minimo)
    granel = bool(a_granel)

    if (
        compra < Decimal("0.00")
        or venta < Decimal("0.00")
        or mayoreo < Decimal("0.00")
        or existencia < Decimal("0.000")
        or minimo < Decimal("0.000")
    ):
        raise ValueError("Los precios, el stock y el stock mínimo no pueden ser negativos.")
    if not granel and a_milesimas(existencia) % 1000 != 0:
        raise ValueError("El stock debe ser un número entero para productos que no son a granel.")

    dep_id = None
    if departamento_id not in (None, ""):
        dep_id = int(departamento_id)

    return codigo, nombre, compra, venta, mayoreo, existencia, minimo, dep_id, granel


def buscar_por_codigo(codigo: str, incluir_inactivos: bool = False) -> dict | None:
    codigo = str(codigo).strip()
    sql = "SELECT * FROM productos WHERE codigo = ?"
    if not incluir_inactivos:
        sql += " AND activo = 1"
    with conectar() as conexion:
        fila = conexion.execute(sql, (codigo,)).fetchone()
    return _fila_a_producto(fila)


def obtener_todos_los_productos(
    incluir_inactivos: bool = False,
    departamento_id: int | None = None,
) -> list[dict]:
    condiciones: list[str] = []
    params: list = []
    if not incluir_inactivos:
        condiciones.append("activo = 1")
    if departamento_id is not None:
        condiciones.append("departamento_id = ?")
        params.append(int(departamento_id))

    sql = "SELECT * FROM productos"
    if condiciones:
        sql += f" WHERE {' AND '.join(condiciones)}"
    sql += " ORDER BY nombre"

    with conectar() as conexion:
        filas = conexion.execute(sql, params).fetchall()
    return [_fila_a_producto(fila) for fila in filas]


def agregar_producto(
    codigo,
    nombre,
    precio_compra,
    precio_venta,
    stock,
    a_granel: bool = False,
    precio_mayoreo=0,
    stock_minimo=UMBRAL_STOCK_BAJO,
    departamento_id: int | None = None,
) -> dict:
    codigo, nombre, compra, venta, mayoreo, existencia, minimo, dep_id, granel = _validar_producto(
        codigo,
        nombre,
        precio_compra,
        precio_venta,
        stock,
        a_granel=a_granel,
        precio_mayoreo=precio_mayoreo,
        stock_minimo=stock_minimo,
        departamento_id=departamento_id,
    )
    compra_centavos = a_centavos(compra)
    venta_centavos = a_centavos(venta)
    mayoreo_centavos = a_centavos(mayoreo)
    stock_milesimas = a_milesimas(existencia)
    minimo_milesimas = a_milesimas(minimo)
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
                SET nombre = ?, precio_compra = ?, precio_venta = ?, precio_mayoreo = ?,
                    stock = ?, stock_minimo = ?, departamento_id = ?, a_granel = ?, activo = 1
                WHERE codigo = ?
                """,
                (
                    nombre,
                    compra_centavos,
                    venta_centavos,
                    mayoreo_centavos,
                    stock_milesimas,
                    minimo_milesimas,
                    dep_id,
                    granel_int,
                    codigo,
                ),
            )
        else:
            conexion.execute(
                """
                INSERT INTO productos (
                    codigo, nombre, precio_compra, precio_venta, precio_mayoreo,
                    stock, stock_minimo, departamento_id, a_granel, activo
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    codigo,
                    nombre,
                    compra_centavos,
                    venta_centavos,
                    mayoreo_centavos,
                    stock_milesimas,
                    minimo_milesimas,
                    dep_id,
                    granel_int,
                ),
            )

    return {
        "codigo": codigo,
        "nombre": nombre,
        "precio_compra": compra,
        "precio_venta": venta,
        "precio_mayoreo": mayoreo,
        "stock": existencia,
        "stock_minimo": minimo,
        "departamento_id": dep_id,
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
    precio_mayoreo=0,
    stock_minimo=UMBRAL_STOCK_BAJO,
    departamento_id: int | None = None,
) -> bool:
    codigo, nombre, compra, venta, mayoreo, existencia, minimo, dep_id, granel = _validar_producto(
        codigo,
        nombre,
        precio_compra,
        precio_venta,
        stock,
        a_granel=a_granel,
        precio_mayoreo=precio_mayoreo,
        stock_minimo=stock_minimo,
        departamento_id=departamento_id,
    )
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            UPDATE productos
            SET nombre = ?, precio_compra = ?, precio_venta = ?, precio_mayoreo = ?,
                stock = ?, stock_minimo = ?, departamento_id = ?, a_granel = ?
            WHERE codigo = ? AND activo = 1
            """,
            (
                nombre,
                a_centavos(compra),
                a_centavos(venta),
                a_centavos(mayoreo),
                a_milesimas(existencia),
                a_milesimas(minimo),
                dep_id,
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
