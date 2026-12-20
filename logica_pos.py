# ======================================================================
# PROYECTO: POS_Abarrotes
# ARCHIVO: logica_pos.py
# Motor de inventario, productos y registro de ventas.
# ======================================================================
import sqlite3
import time
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from database import a_centavos, a_pesos, conectar


def centavos(monto):
    """Convierte un importe a Decimal con dos decimales."""
    try:
        return Decimal(str(monto)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El importe debe ser numérico.") from None


def _fila_a_producto(fila):
    """Convierte una fila de SQLite al diccionario que usa la interfaz."""
    if fila is None:
        return None
    return {
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "precio_compra": float(a_pesos(fila["precio_compra"])),
        "precio_venta": float(a_pesos(fila["precio_venta"])),
        "stock": int(fila["stock"]),
    }


def buscar_por_codigo(codigo):
    codigo = str(codigo).strip()
    with conectar() as conexion:
        fila = conexion.execute(
            "SELECT * FROM productos WHERE codigo = ?", (codigo,)
        ).fetchone()
    return _fila_a_producto(fila)


def obtener_todos_los_productos():
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT * FROM productos ORDER BY nombre"
        ).fetchall()
    return [_fila_a_producto(fila) for fila in filas]

def _validar_producto(codigo, nombre, precio_compra, precio_venta, stock):
    codigo = str(codigo).strip()
    nombre = str(nombre).strip()
    if not codigo:
        raise ValueError("El código de barras no puede estar vacío.")
    if not nombre:
        raise ValueError("El nombre del producto no puede estar vacío.")
    try:
        compra = float(precio_compra)
        venta = float(precio_venta)
        existencia = int(stock)
    except (ValueError, TypeError):
        raise ValueError("Precios y stock deben ser valores numéricos válidos.") from None
    if compra < 0 or venta < 0 or existencia < 0:
        raise ValueError("Los precios y el stock no pueden ser negativos.")
    return codigo, nombre, compra, venta, existencia


def agregar_producto(codigo, nombre, precio_compra, precio_venta, stock):
    codigo, nombre, compra, venta, existencia = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock
    )
    try:
        with conectar() as conexion:
            conexion.execute(
                """
                INSERT INTO productos (codigo, nombre, precio_compra, precio_venta, stock)
                VALUES (?, ?, ?, ?, ?)
                """,
                (codigo, nombre, a_centavos(compra), a_centavos(venta), existencia),
            )
    except sqlite3.IntegrityError:
        raise ValueError(f"Ya existe un producto con el código '{codigo}'.") from None

    return {
        "codigo": codigo,
        "nombre": nombre,
        "precio_compra": compra,
        "precio_venta": venta,
        "stock": existencia,
    }


def actualizar_producto(codigo, nombre, precio_compra, precio_venta, stock):
    codigo, nombre, compra, venta, existencia = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock
    )
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            UPDATE productos
            SET nombre = ?, precio_compra = ?, precio_venta = ?, stock = ?
            WHERE codigo = ?
            """,
            (nombre, a_centavos(compra), a_centavos(venta), existencia, codigo),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"No se encontró el producto con código '{codigo}'.")
    return True


def actualizar_stock(codigo, cantidad):
    codigo = str(codigo).strip()
    delta = int(cantidad)
    with conectar() as conexion:
        fila = conexion.execute(
            "SELECT * FROM productos WHERE codigo = ?", (codigo,)
        ).fetchone()
        if fila is None:
            raise ValueError("Producto no encontrado.")

        nuevo_stock = int(fila["stock"]) + delta
        if nuevo_stock < 0:
            raise ValueError("No hay suficiente stock disponible.")

        conexion.execute(
            "UPDATE productos SET stock = ? WHERE codigo = ?",
            (nuevo_stock, codigo),
        )
        actualizado = conexion.execute(
            "SELECT * FROM productos WHERE codigo = ?", (codigo,)
        ).fetchone()
    return _fila_a_producto(actualizado)


def eliminar_producto(codigo):
    codigo = str(codigo).strip()
    with conectar() as conexion:
        cursor = conexion.execute(
            "DELETE FROM productos WHERE codigo = ?", (codigo,)
        )
        if cursor.rowcount == 0:
            raise ValueError("El producto a eliminar no existe.")
    return True


def cargar_ventas():
    """Devuelve el historial de ventas con sus renglones desde SQLite."""
    with conectar() as conexion:
        fila_ventas = conexion.execute(
            "SELECT * FROM ventas ORDER BY id ASC"
        ).fetchall()

        ventas = []
        for v in fila_ventas:
            filas_detalles = conexion.execute(
                "SELECT * FROM detalle_venta WHERE venta_id = ? ORDER BY id ASC",
                (v["id"],),
            ).fetchall()

            productos = [
                {
                    "codigo": d["codigo"],
                    "nombre": d["nombre"],
                    "cantidad": int(d["cantidad"]),
                    "precio": a_pesos(d["precio_unitario"]),
                    "importe": a_pesos(d["subtotal"]),
                }
                for d in filas_detalles
            ]

            ventas.append({
                "id_venta": v["id_venta"],
                "fecha": v["fecha"],
                "total": a_pesos(v["total"]),
                "efectivo": a_pesos(v["efectivo"]),
                "cambio": a_pesos(v["cambio"]),
                "productos": productos,
            })

    return ventas


def procesar_venta(items_venta, efectivo=0.0):
    """Registra el ticket y descuenta existencias en una sola transacción SQLite.

    Los renglones VARIOS no descuentan stock. Si cualquier validación o escritura falla,
    la transacción se revierte automáticamente y el inventario queda intacto.
    """
    if not items_venta:
        raise ValueError("El carrito está vacío.")

    pago_centavos = a_centavos(efectivo)
    ahora = datetime.now()
    id_venta = f"{int(time.time() * 1000000)}"
    fecha = ahora.strftime("%Y-%m-%d %H:%M:%S")

    with conectar() as conexion:
        cantidades = {}
        detalles = []
        total_centavos = 0

        for item in items_venta:
            codigo = str(item.get("codigo", "")).strip()
            cantidad = int(item.get("cantidad", 0))

            if cantidad <= 0:
                raise ValueError("La cantidad de items es menor a 0")

            if codigo == "VARIOS":
                precio_centavos = a_centavos(item.get("precio", item.get("precio_venta", 0)))
                if precio_centavos <= 0:
                    raise ValueError("El precio no puede ser menor o igual a cero.")
                nombre = str(item.get("nombre", "ARTICULO VARIOS")).strip() or "ARTICULO VARIOS"
            else:
                producto = conexion.execute(
                    "SELECT codigo, nombre, precio_venta, stock FROM productos WHERE codigo = ?",
                    (codigo,),
                ).fetchone()
                if producto is None:
                    raise ValueError(f"El producto con código '{codigo}' ya no existe.")

                precio_centavos = int(producto["precio_venta"])
                nombre = producto["nombre"]
                cantidades[codigo] = cantidades.get(codigo, 0) + cantidad

            subtotal_centavos = precio_centavos * cantidad
            total_centavos += subtotal_centavos
            detalles.append({
                "codigo": codigo,
                "nombre": nombre,
                "cantidad": cantidad,
                "precio_centavos": precio_centavos,
                "subtotal_centavos": subtotal_centavos,
            })

        # Validar stock acumulado de todos los productos inventariados
        for codigo, cantidad_total in cantidades.items():
            producto = conexion.execute(
                "SELECT nombre, stock FROM productos WHERE codigo = ?",
                (codigo,),
            ).fetchone()
            if int(producto["stock"]) < cantidad_total:
                raise ValueError(
                    f"Stock insuficiente para '{producto['nombre']}'. "
                    f"Disponible: {producto['stock']}."
                )

        if pago_centavos < total_centavos:
            raise ValueError("El efectivo es insuficiente.")

        cambio_centavos = pago_centavos - total_centavos

        # Guardar venta, detalles y descuento de stock dentro de la misma transacción
        cursor = conexion.execute(
            """
            INSERT INTO ventas (id_venta, fecha, total, efectivo, cambio)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_venta, fecha, total_centavos, pago_centavos, cambio_centavos),
        )
        venta_id = cursor.lastrowid

        for d in detalles:
            conexion.execute(
                """
                INSERT INTO detalle_venta (
                venta_id, codigo, nombre, cantidad, precio_unitario, subtotal)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    venta_id,
                    d["codigo"],
                    d["nombre"],
                    d["cantidad"],
                    d["precio_centavos"],
                    d["subtotal_centavos"],
                ),
            )

        for codigo, cantidad_total in cantidades.items():
            conexion.execute(
                "UPDATE productos SET stock = stock - ? WHERE codigo = ?",
                (cantidad_total, codigo),
            )

    return {
        "id_venta": id_venta,
        "fecha": fecha,
        "total": a_pesos(total_centavos),
        "efectivo": a_pesos(pago_centavos),
        "cambio": a_pesos(cambio_centavos),
        "productos": [
            {
                "codigo": d["codigo"],
                "nombre": d["nombre"],
                "cantidad": d["cantidad"],
                "precio": a_pesos(d["precio_centavos"]),
                "importe": a_pesos(d["subtotal_centavos"]),
            }
            for d in detalles
        ],
    }
