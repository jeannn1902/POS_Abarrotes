"""
Módulo: pruebas_pos.xp
Descripción: Pruebas unitarias automáticas de la lógica de negocio del POS.
Ejecución: python pruebas_pos.py
Autor: Jeancarlo Pérez Pérez
"""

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

# Contadores globales de resultados
pruebas_pasadas = 0
pruebas_fallidas = 0

# Archivos independientes de las pruebas (no tocan los JSON reales)
logica_pos.ARCHIVO_INVENTARIO = "pruebas_inventario.json"
logica_pos.ARCHIVO_VENTAS = "pruebas_ventas.json"


def verificar(descripcion, condicion):
    """Registra el resultado de una prueba que evalúa una condición booleana."""
    global pruebas_pasadas, pruebas_fallidas

    if condicion:
        print(f"  [PASÓ] {descripcion}")
        pruebas_pasadas += 1
    else:
        print(f"  [FALLÓ] {descripcion}")
        pruebas_fallidas += 1


def verificar_error(descripcion, funcion, mensaje_parcial=""):
    """Registra el resultado de una prueba que debe lanzar ValueError."""
    global pruebas_pasadas, pruebas_fallidas

    try:
        funcion()
        print(f"  [FALLÓ] {descripcion} -> No lanzó ValueError.")
        pruebas_fallidas += 1
    except ValueError as e:
        if mensaje_parcial and mensaje_parcial.lower() not in str(e).lower():
            print(f"  [FALLÓ] {descripcion} -> Mensaje inesperado: '{e}'")
            pruebas_fallidas += 1
        else:
            print(f"  [PASÓ] {descripcion}")
            pruebas_pasadas += 1
    except Exception as e:  # noqa: BLE001
        print(f"  [FALLÓ] {descripcion} -> Error inesperado: {type(e).__name__}: {e}")
        pruebas_fallidas += 1


print("=" * 75)
print("PRUEBAS POS_ABARROTES - LÓGICA DE NEGOCIO".center(75))
print("=" * 75)

try:
    guardar_inventario([])
    guardar_ventas([])

    # ========== [ MÓDULO: Registro de Productos ] ==========
    print("\n[ Módulo: Registro de Productos ]")
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    prod = buscar_por_codigo("75010001")
    verificar("Agregar producto válido", prod is not None and prod["nombre"] == "Galletas" and prod["stock"] == 10)
    verificar_error("Evitar código duplicado", lambda: agregar_producto("75010001", "Dup", 12.0, 15.0, 5), "ya existe")
    verificar_error("Evitar stock negativo", lambda: agregar_producto("75010002", "Papas", 10.0, 15.0, -5), "negativo")

    # ========== [ MÓDULO: Actualización de Stock ] ==========
    print("\n[ Módulo: Actualización de Stock ]")
    verificar("Reabastecer stock (+5)", actualizar_stock("75010001", 5)["stock"] == 15)
    verificar("Descontar stock (-3)", actualizar_stock("75010001", -3)["stock"] == 12)
    verificar_error("Evitar stock insuficiente", lambda: actualizar_stock("75010001", -20), "no hay suficiente")

    # ========== [ MÓDULO: Eliminación ] ==========
    print("\n[ Módulo: Eliminación ]")
    verificar("Eliminar producto existente", eliminar_producto("75010001") is True and buscar_por_codigo("75010001") is None)
    verificar_error("Error al eliminar inexistete", lambda: eliminar_producto("999999999"), "no existe")

    # ========== [ MÓDULO: Procesamiento de Ventas ] ==========
    print("\n[ Módulo: Procesamiento de Ventas ]")
    guardar_inventario([])
    guardar_ventas([])
    agregar_producto("111", "Coca Cola", 15.0, 20.0, 10)
    agregar_producto("222", "Gansito", 15.0, 22.0, 5)
    agregar_producto("333", "Mazapán", 5.0, 8.0, 2)

    ticket = procesar_venta([{"codigo": "111", "cantidad": 2}], 50.0)
    verificar(
        "Venta exitosa, precio real y cambio",
        ticket["total"] == Decimal("40.00")
        and ticket["cambio"] == Decimal("10.0")
        and buscar_por_codigo("111")["stock"] == 8,
    )

    verificar_error("Evitar cobro con pago insuficiente", lambda: procesar_venta([{"codigo": "222", "cantidad": 1}], 20.0), "insuficiente")
    verificar_error("Evitar venta si no hay stock", lambda: procesar_venta([{"codigo": "333", "cantidad": 5}], 50.0), "stock insuficiente")
    verificar_error("Evitar cobrar carrito vacío", lambda: procesar_venta([], 100.0), "vacío")

    # Casos extra
    verificar_error("Rechazar producto inexistente", lambda: procesar_venta([{"codigo": "999", "cantidad": 1}], 50.0), "ya no existe")
    verificar_error(
        "Rechazar producto repetido que supera stock",
        lambda: procesar_venta([{"codigo": "333", "cantidad": 2}, {"codigo": "333", "cantidad": 1}], 100.0),
        "stock insuficiente",
    )

    ticket_varios = procesar_venta(
        [{"codigo": "VARIOS", "nombre": "Dulces", "precio": 12.5, "cantidad": 2}], 30.0
    )
    verificar(
        "Cobrar artículo VARIOS sin afectar stock",
        ticket_varios["total"] == Decimal("25.00")
        and ticket_varios["cambio"] == Decimal("5.00")
        and buscar_por_codigo("111")["stock"] == 8,
    )

finally:
    # ========== LIMPIEZA DE ARCHIVOS TEMPORALES ==========
    for ruta in (logica_pos.ARCHIVO_INVENTARIO, logica_pos.ARCHIVO_VENTAS):
        if os.path.exists(ruta):
            os.remove(ruta)


# ========== RESUMEN FINAL ==========
total_pruebas = pruebas_pasadas + pruebas_fallidas

print()
print("=" * 75)
print("RESUMEN DE RESULTADOS".center(75))
print("=" * 75)
print(f"  Prueba realizadas: {total_pruebas}")
print(f"  Pruebas aprobadas: {pruebas_pasadas}")
print(f"  Pruebas fallidas: {pruebas_fallidas}")

if pruebas_fallidas == 0:
    print("\n  [ÉXITO TOTAL] Todas las pruebas fueron aprobadas.")
else:
    print("\n  [ATENCIÓN] Algunas pruebas necesitan revisión.")

print("=" * 75)