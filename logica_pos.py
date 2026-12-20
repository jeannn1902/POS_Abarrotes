# ======================================================================
# PROYECTO: POS_Abarrotes
# ARCHIVO: logica_pos.py
# Motor de inventario, productos y registro de ventas.
# ======================================================================
import json
import os
import time
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_INVENTARIO = os.path.join(BASE_DIR, "inventario.json")
ARCHIVO_VENTAS = os.path.join(BASE_DIR, "ventas.json")


def _leer_json(ruta, valor_por_defecto):
    if not os.path.exists(ruta):
        return valor_por_defecto.copy() if isinstance(valor_por_defecto, list) else valor_por_defecto
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, type(valor_por_defecto)) else valor_por_defecto
    except (json.JSONDecodeError, OSError):
        return valor_por_defecto.copy() if isinstance(valor_por_defecto, list) else valor_por_defecto


def _guardar_json(ruta, datos):
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(
            convertir_decimal(datos),
            archivo,
            indent=4,
            ensure_ascii=False
        )
    os.replace(temporal, ruta)


def convertir_decimal(datos):
    if isinstance(datos, Decimal):
        return float(datos)

    if isinstance(datos, dict):
        return {
            clave: convertir_decimal(valor)
            for clave, valor in datos.items()
        }

    if isinstance(datos, list):
        return [convertir_decimal(item) for item in datos]

    return datos


def centavos(monto):
    """Convierte un importe a Decimal con dos decimales."""
    try:
        return Decimal(str(monto)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El importe debe ser numérico.") from None


def cargar_inventario():
    return _leer_json(ARCHIVO_INVENTARIO, [])


def guardar_inventario(productos):
    _guardar_json(ARCHIVO_INVENTARIO, productos)


def buscar_por_codigo(codigo):
    codigo = str(codigo).strip()
    return next((p for p in cargar_inventario() if str(p.get("codigo", "")).strip() == codigo), None)


def obtener_todos_los_productos():
    return cargar_inventario()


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
    inventario = cargar_inventario()
    if any(str(p.get("codigo")) == codigo for p in inventario):
        raise ValueError(f"Ya existe un producto con el código '{codigo}'.")
    producto = {
        "codigo": codigo, "nombre": nombre,
        "precio_compra": compra, "precio_venta": venta, "stock": existencia
    }
    inventario.append(producto)
    guardar_inventario(inventario)
    return producto


def actualizar_producto(codigo, nombre, precio_compra, precio_venta, stock):
    codigo, nombre, compra, venta, existencia = _validar_producto(
        codigo, nombre, precio_compra, precio_venta, stock
    )
    inventario = cargar_inventario()
    for producto in inventario:
        if str(producto.get("codigo")) == codigo:
            producto.update({
                "nombre": nombre, "precio_compra": compra,
                "precio_venta": venta, "stock": existencia
            })
            guardar_inventario(inventario)
            return True
    raise ValueError(f"No se encontró el producto con código '{codigo}'.")


def actualizar_stock(codigo, cantidad):
    inventario = cargar_inventario()
    codigo = str(codigo).strip()
    for producto in inventario:
        if str(producto.get("codigo")) == codigo:
            nuevo_stock = int(producto.get("stock", 0)) + int(cantidad)
            if nuevo_stock < 0:
                raise ValueError("No hay suficiente stock disponible.")
            producto["stock"] = nuevo_stock
            guardar_inventario(inventario)
            return producto
    raise ValueError("Producto no encontrado.")


def eliminar_producto(codigo):
    inventario = cargar_inventario()
    codigo = str(codigo).strip()
    filtrados = [p for p in inventario if str(p.get("codigo")) != codigo]
    if len(filtrados) == len(inventario):
        raise ValueError("El producto a eliminar no existe.")
    guardar_inventario(filtrados)
    return True


def cargar_ventas():
    return _leer_json(ARCHIVO_VENTAS, [])


def guardar_ventas(ventas):
    _guardar_json(ARCHIVO_VENTAS, ventas)


def procesar_venta(items_venta, efectivo=0.0):
    """Registra el ticket y descuenta existencias de artículos inventariados.

    Los renglones VARIOS no pertenecen al inventario y por eso no descuentan stock.
    Primero valida todas las existencias y después guarda el inventario una sola vez,
    evitando descuentos parciales si algún producto no tiene stock suficiente.
    """
    if not items_venta:
        raise ValueError("El carrito está vacío.")

    inventario = cargar_inventario()
    por_codigo = {str(p.get("codigo")): p for p in inventario}
    cantidades = {}

    total = centavos(0)

    for item in items_venta:
        codigo = str(item.get("codigo", ""))
        cantidad = int(item.get("cantidad", 0))

        if cantidad <= 0:
            raise ValueError("La cantidad de items es menor a 0")

        if codigo == "VARIOS":
            precio = centavos(item.get("precio", item.get("precio_venta", 0)))
            if precio <= 0:
                raise ValueError("El precio no puede ser menor o igual a cero.")
        else:
            producto = por_codigo.get(codigo)
            if producto is None:
                raise ValueError(f"El producto con código '{codigo}' ya no existe.")

            precio = centavos(producto.get("precio_venta", 0))
            cantidades[codigo] = cantidades.get(codigo, 0) + cantidad
        
        total += centavos(precio * cantidad)

    for codigo, cantidad in cantidades.items():
        producto = por_codigo.get(codigo)
        if producto is None:
            raise ValueError(f"El producto con código '{codigo}' ya no existe.")
        
        if cantidad <= 0 or int(producto.get("stock", 0)) < cantidad:
            raise ValueError(
                f"Stock insuficiente para '{producto.get('nombre', codigo)}'. "
                f"Disponible: {producto.get('stock', 0)}."
            )

    for codigo, cantidad in cantidades.items():
        por_codigo[codigo]["stock"] = int(por_codigo[codigo].get("stock", 0)) - cantidad

    ventas = cargar_ventas()
    ahora = datetime.now()
    id_venta = f"{int(time.time() * 1000000)}"
    pago = centavos(efectivo)

    if pago < total:
        raise ValueError("El efectivo es insuficiente.")

    vuelto = centavos(pago - total)
    nueva_venta = {
        "id_venta": id_venta,
        "fecha": ahora.strftime("%Y-%m-%d %H:%M:%S"),
        "total": total,
        "efectivo": pago,
        "cambio": vuelto,
        "productos": [dict(item) for item in items_venta]
    }

    # Validación completa antes de persistir. Si guardar ventas falla, no se ha
    # modificado todavía el inventario en disco.
    ventas.append(nueva_venta)
    guardar_ventas(ventas)
    guardar_inventario(inventario)
    return nueva_venta