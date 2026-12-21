from decimal import Decimal

import pytest

from core.errores import ProductoDuplicado, ProductoNoEncontrado, StockInsuficiente
from core.inventario import actualizar_stock
from core.productos import (
    actualizar_producto,
    agregar_producto,
    buscar_por_codigo,
    eliminar_producto,
)


def test_agregar_producto_valido():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    prod = buscar_por_codigo("75010001")
    assert prod is not None
    assert prod["nombre"] == "Galletas"
    assert prod["stock"] == 10


def test_conservar_ceros_a_la_izquierda():
    agregar_producto("00123", "Bolillo tradicional", 1.5, 3.0, 50)
    prod = buscar_por_codigo("00123")
    assert prod is not None
    assert prod["codigo"] == "00123"


def test_evitar_codigo_duplicado():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    with pytest.raises(ProductoDuplicado):
        agregar_producto("75010001", "Dup", 12.0, 15.0, 5)


def test_evitar_stock_negativo():
    with pytest.raises(ValueError, match="(?i)negativo"):
        agregar_producto("75010002", "Papas", 10.0, 15.0, -5)


def test_actualizar_producto_existente():
    agregar_producto("00123", "Bolillo", 1.5, 3.0, 10)
    assert actualizar_producto("00123", "Bolillo grande", 2.0, 4.5, 25) is True
    prod = buscar_por_codigo("00123")
    assert prod["nombre"] == "Bolillo grande"
    assert prod["precio_compra"] == Decimal("2.00")
    assert prod["precio_venta"] == Decimal("4.50")
    assert prod["stock"] == 25


def test_actualizar_producto_inexistente():
    with pytest.raises(ProductoNoEncontrado):
        actualizar_producto("999999", "Nada", 1.0, 2.0, 1)


def test_reabastecer_stock():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    assert actualizar_stock("75010001", 5)["stock"] == 15


def test_descontar_stock():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 15)
    assert actualizar_stock("75010001", -3)["stock"] == 12


def test_evitar_stock_insuficiente():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    with pytest.raises(StockInsuficiente):
        actualizar_stock("75010001", -20)


def test_eliminar_producto_existente():
    agregar_producto("75010001", "Galletas", 12.0, 15.0, 10)
    assert eliminar_producto("75010001") is True
    assert buscar_por_codigo("75010001") is None


def test_error_al_eliminar_inexistente():
    with pytest.raises(ProductoNoEncontrado):
        eliminar_producto("999999999")


def test_reactivar_producto_eliminado():
    agregar_producto("777", "Sabritas Original", 12.0, 18.0, 5)
    eliminar_producto("777")
    assert buscar_por_codigo("777") is None

    reactivado = agregar_producto("777", "Sabritas Adobadas", 13.0, 20.0, 10)
    assert reactivado["activo"] is True
    assert reactivado["nombre"] == "Sabritas Adobadas"
    assert reactivado["stock"] == 10

    guardado = buscar_por_codigo("777")
    assert guardado is not None
    assert guardado["precio_venta"] == Decimal("20.00")
