from decimal import Decimal

import pytest

from core.caja import abrir_turno
from core.dinero import a_centavos, a_pesos, parse_pesos
from core.errores import (
    EfectivoInsuficiente,
    ProductoNoEncontrado,
    StockInsuficiente,
    TurnoRequerido,
)
from core.productos import agregar_producto, buscar_por_codigo
from core.ventas import cancelar_venta, cargar_ventas, procesar_venta


@pytest.fixture
def inventario_base():
    agregar_producto("111", "Coca Cola", 15.0, 20.0, 10)
    agregar_producto("222", "Gansito", 15.0, 22.0, 5)
    agregar_producto("333", "Mazapán", 5.0, 8.0, 2)
    abrir_turno(100.0)


def test_venta_exitosa_precio_real_y_cambio(inventario_base):
    ticket = procesar_venta([{"codigo": "111", "cantidad": 2}], 50.0)
    assert ticket["id_venta"] == "000001"
    assert ticket["total"] == Decimal("40.00")
    assert ticket["cambio"] == Decimal("10.00")
    assert buscar_por_codigo("111")["stock"] == 8


def test_evitar_cobro_con_pago_insuficiente(inventario_base):
    with pytest.raises(EfectivoInsuficiente):
        procesar_venta([{"codigo": "222", "cantidad": 1}], 20.0)


def test_evitar_venta_si_no_hay_stock(inventario_base):
    with pytest.raises(StockInsuficiente):
        procesar_venta([{"codigo": "333", "cantidad": 5}], 50.0)


def test_evitar_cobrar_carrito_vacio(inventario_base):
    with pytest.raises(ValueError, match="(?i)vacío"):
        procesar_venta([], 100.0)


def test_rechazar_producto_inexistente(inventario_base):
    with pytest.raises(ProductoNoEncontrado):
        procesar_venta([{"codigo": "999", "cantidad": 1}], 50.0)


def test_rechazar_producto_repetido_que_supera_stock(inventario_base):
    with pytest.raises(StockInsuficiente):
        procesar_venta(
            [{"codigo": "333", "cantidad": 2}, {"codigo": "333", "cantidad": 1}],
            100.0,
        )


def test_cobrar_articulo_varios_sin_afectar_stock(inventario_base):
    ticket = procesar_venta(
        [{"codigo": "VARIOS", "nombre": "Dulces", "precio": 12.5, "cantidad": 2}],
        30.0,
    )
    assert ticket["total"] == Decimal("25.00")
    assert ticket["cambio"] == Decimal("5.00")
    assert buscar_por_codigo("111")["stock"] == 10


def test_varios_precio_cero_rechazado():
    with pytest.raises(ValueError, match="(?i)menor o igual a cero"):
        procesar_venta(
            [{"codigo": "VARIOS", "nombre": "Dulces", "precio": 0, "cantidad": 1}],
            10.0,
        )


@pytest.mark.parametrize("cantidad", [0, -2])
def test_cantidad_no_positiva_rechazada(inventario_base, cantidad):
    with pytest.raises(ValueError, match="(?i)mayor a 0"):
        procesar_venta([{"codigo": "111", "cantidad": cantidad}], 50.0)


def test_cargar_ventas_devuelve_historial(inventario_base):
    t1 = procesar_venta([{"codigo": "111", "cantidad": 1}], 20.0)
    t2 = procesar_venta([{"codigo": "222", "cantidad": 2}], 50.0)

    ventas = cargar_ventas()
    assert len(ventas) == 2
    assert ventas[0]["id_venta"] == t1["id_venta"]
    assert ventas[0]["total"] == Decimal("20.00")
    assert ventas[1]["id_venta"] == t2["id_venta"]
    assert ventas[1]["productos"][0]["cantidad"] == 2
    assert ventas[1]["productos"][0]["importe"] == Decimal("44.00")


def test_venta_sin_turno_abierto_lanza_error():
    agregar_producto("999", "Pan", 5.0, 10.0, 5)
    with pytest.raises(TurnoRequerido):
        procesar_venta([{"codigo": "999", "cantidad": 1}], 20.0)


def test_redondeo_half_up():
    assert a_centavos("10.005") == 1001
    assert a_pesos(1001) == Decimal("10.01")
    assert parse_pesos("$1,250.50") == Decimal("1250.50")


def test_cancelar_venta_devuelve_stock_y_se_excluye_de_activas(inventario_base):
    ticket = procesar_venta([{"codigo": "111", "cantidad": 3}], 100.0)
    assert buscar_por_codigo("111")["stock"] == 7

    cancelada = cancelar_venta(ticket["id_venta"], motivo="Cliente devolvió")
    assert cancelada["estado"] == "cancelada"
    assert buscar_por_codigo("111")["stock"] == 10

    assert cargar_ventas() == []
    todas = cargar_ventas(incluir_canceladas=True)
    assert len(todas) == 1
    assert todas[0]["estado"] == "cancelada"
    assert todas[0]["motivo_cancelacion"] == "Cliente devolvió"


def test_cancelar_venta_inexistente_o_repetida_lanza_error(inventario_base):
    with pytest.raises(ValueError, match="No se encontró"):
        cancelar_venta("999999")

    ticket = procesar_venta([{"codigo": "222", "cantidad": 1}], 50.0)
    cancelar_venta(ticket["id_venta"])
    with pytest.raises(ValueError, match="ya está cancelada"):
        cancelar_venta(ticket["id_venta"])
