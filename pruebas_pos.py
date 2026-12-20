# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# FECHA: 9 de noviembre del 2026
# ARCHIVO: pruebas_pos.py
# ======================================================================
import os
from decimal import Decimal

import logica_pos
from logica_pos import (
    actualizar_stock,
    agregar_producto,
    buscar_por_codigo,
    eliminar_producto,
    guardar_inventario,
    guardar_ventas,
    procesar_venta,
)


def reiniciar_inventario():
    """Limpia el archivo de datos antes de ejecutar las pruebas."""
    guardar_inventario([])

def reiniciar_ventas():
    """Limpia el archivo de ventas antes de las pruebas."""
    guardar_ventas([])

def probar_caso(nombre, funcion_prueba):
    try:
        funcion_prueba()
        print(f"  [OK] {nombre}")
    except AssertionError as e:
        print(f"  [FAIL] {nombre} -> {e}")
    except Exception as e:  # noqa: BLE001
        print(f"  [ERROR] {nombre} -> Error inesperado: {type(e).__name__}: {e}")

def probar_error_esperado(nombre, funcion_que_falla, excepcion_esperada, mensaje_parcial=""):
    try:
        funcion_que_falla()
        print(f"  [FAIL] {nombre} -> Se esperaba {excepcion_esperada.__name__} pero no ocurrió ningún error.")
    except excepcion_esperada as e:
        if mensaje_parcial and mensaje_parcial.lower() not in str(e).lower():
            print(f"  [FAIL] {nombre} -> Ocurrió {excepcion_esperada.__name__}, pero el mensaje '{e}' no contiene '{mensaje_parcial}'.")
        else:
            print(f"  [OK] {nombre}")
    except Exception as e:  # noqa: BLE001
        print(f"  [FAIL] {nombre} -> Ocurrió {type(e).__name__} en lugar de {excepcion_esperada.__name__}: {e}")


# ----------------------------------------------------------------------
# FUNCIONES INDIVIDUALES DE PRUEBA
# ----------------------------------------------------------------------

# --- 1. Pruebas de Registro ---
def test_agregar_valido():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    prod = buscar_por_codigo("75010001")
    assert prod is not None, "El producto debería existir en el inventario."
    assert prod["nombre"] == "Galletas", f"Se esperaba 'Galletas', se obtuvo '{prod['nombre']}'."
    assert prod["stock"] == 10, f"Se esperaba stock 10, se obtuvo {prod['stock']}."

def test_agregar_duplicado():
    agregar_producto("75010001", "Galletas Duplicadas", 12.0, 15.0, 5)

def test_agregar_stock_negativo():
    agregar_producto("75010002", "Papas", 10.0, 15.0, -5)

# --- 2. Pruebas de Stock ---
def test_stock_incremento():
    prod = actualizar_stock("75010001", 5)
    assert prod["stock"] == 15, f"Se esperaba stock 15 tras reabastecer, se obtuvo {prod['stock']}."

def test_stock_descuento():
    prod = actualizar_stock("75010001", -3)
    assert prod["stock"] == 12, f"Se esperaba stock de 12 tras venta, se obtuvo {prod['stock']}."

def test_stock_insuficiente():
    actualizar_stock("75010001", -20)

# --- 3. Pruebas de Eliminación ---
def test_eliminar_valido():
    resultado = eliminar_producto("75010001")
    assert resultado is True, "Debería retornar True al eliminar."
    assert buscar_por_codigo("75010001") is None, "El producto no debería existir tras ser eliminado."

def test_eliminar_inexistente():
    eliminar_producto("999999999")

# --- 4. Pruebas de Ventas (Motor de Cobro) ---
def test_venta_exitosa():
    # 1. Preparamos el terreno
    reiniciar_inventario()
    reiniciar_ventas()
    agregar_producto("111", "Coca Cola", 15.0, 20.0, 10)
    
    # 2. Armamos el carrito (Lleva 2 refrescos = $40.00 total)
    carrito = [{"codigo": "111", "cantidad": 2}]
    
    # 3. Pagamos con un billete de $50
    ticket = procesar_venta(carrito, 50.0)
    
    # 4. Verificamos resultados
    assert ticket["total"] == Decimal("40.00"), f"Se esperaba total 40.0, se obtuvo {ticket['total']}"
    assert ticket["cambio"] == Decimal("10.00"), f"Se esperaba cambio 10.0, se obtuvo {ticket['cambio']}"
    
    # 5. Verificamos que el stock bajó a 8
    prod = buscar_por_codigo("111")
    assert prod["stock"] == 8, f"Se esperaba stock 8, se obtuvo {prod['stock']}"

def test_venta_efectivo_insuficiente():
    reiniciar_inventario()
    agregar_producto("222", "Gansito", 15.0, 22.0, 5)
    carrito = [{"codigo": "222", "cantidad": 1}]
    # Cuesta 22, pero pagamos con 20
    procesar_venta(carrito, 20.0)

def test_venta_stock_insuficiente():
    reiniciar_inventario()
    agregar_producto("333", "Mazapán", 5.0, 8.0, 2)
    # Solo hay 2, intentamos comprar 5
    carrito = [{"codigo": "333", "cantidad": 5}]
    procesar_venta(carrito, 50.0)

def test_venta_carrito_vacio():
    procesar_venta([], 100.0)

# ----------------------------------------------------------------------
# EJECUCIÓN DE LA SUITE DE PRUEBAS
# ----------------------------------------------------------------------
if __name__ == "__main__":
    try:
        print("=== INICIANDO SUITE DE PRUEBAS DEL POS ===")
        logica_pos.ARCHIVO_INVENTARIO = "pruebas_inventario.json"
        logica_pos.ARCHIVO_VENTAS = "pruebas_ventas.json"
        reiniciar_inventario()

        print("\n[Módulo: Registro de Productos]")
        probar_caso("Agregar producto válido", test_agregar_valido)
        probar_error_esperado("Evitar código duplicado", test_agregar_duplicado, ValueError, "ya existe")
        probar_error_esperado("Evitar stock negativo", test_agregar_stock_negativo, ValueError, "negativo")

        print("\n[Módulo: Actualización de Stock]")
        probar_caso("Reabastecer stock (+5)", test_stock_incremento)
        probar_caso("Vender / Descontar stock (-3)", test_stock_descuento)
        probar_error_esperado("Evitar stock insuficiente", test_stock_insuficiente, ValueError, "no hay suficiente")

        print("\n[Módulo: Eliminación]")
        probar_caso("Eliminar producto existente", test_eliminar_valido)
        probar_error_esperado("Error al eliminar inexistente", test_eliminar_inexistente, ValueError, "no existe")

        print("\n[Módulo: Procesamiento de Ventas]")
        probar_caso("Venta exitosa, descuento y cambio", test_venta_exitosa)
        probar_error_esperado("Evitar cobro con pago insuficiente", test_venta_efectivo_insuficiente, ValueError, "insuficiente")
        probar_error_esperado("Evitar venta si no hay stock", test_venta_stock_insuficiente, ValueError, "stock insuficiente")
        probar_error_esperado("Evitar cobrar carrito vacío", test_venta_carrito_vacio, ValueError, "vacío")

        print("\n=== PRUEBAS FINALIZADAS ===")

    finally:
        for ruta in (logica_pos.ARCHIVO_INVENTARIO, logica_pos.ARCHIVO_VENTAS):
            if os.path.exists(ruta):
                os.remove(ruta)