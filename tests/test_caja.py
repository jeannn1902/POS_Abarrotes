from decimal import Decimal

import pytest

from core.caja import (
    abrir_turno,
    cerrar_turno,
    listar_cortes,
    obtener_turno_actual,
    resumen_turno_actual,
)
from core.errores import NoHayTurnoAbierto, TurnoYaAbierto
from core.productos import agregar_producto
from core.ventas import cancelar_venta, procesar_venta


def test_abrir_turno_y_evitar_duplicado():
    assert obtener_turno_actual() is None

    turno = abrir_turno(500.0, notas="Turno matutino")
    assert turno["estado"] == "abierto"
    assert turno["fondo_inicial"] == Decimal("500.00")
    assert obtener_turno_actual()["id"] == turno["id"]

    with pytest.raises(TurnoYaAbierto):
        abrir_turno(200.0)


def test_resumen_y_cierre_exacto():
    agregar_producto("111", "Coca Cola", 14.0, 20.0, 10)
    abrir_turno(300.0)
    procesar_venta([{"codigo": "111", "cantidad": 2}], 50.0)  # $40.00

    resumen = resumen_turno_actual()
    assert resumen["num_tickets"] == 1
    assert resumen["total_ventas"] == Decimal("40.00")
    assert resumen["ticket_promedio"] == Decimal("40.00")
    assert resumen["efectivo_esperado"] == Decimal("340.00")

    cierre = cerrar_turno(340.0, notas="Sin novedad")
    assert cierre["estado"] == "cerrado"
    assert cierre["diferencia"] == Decimal("0.00")
    assert obtener_turno_actual() is None


def test_cierre_con_faltante_y_sobrante():
    agregar_producto("222", "Gansito", 15.0, 25.0, 10)

    # Faltante
    abrir_turno(100.0)
    procesar_venta([{"codigo": "222", "cantidad": 1}], 50.0)
    c1 = cerrar_turno(120.0)
    assert c1["diferencia"] == Decimal("-5.00")

    # Sobrante
    abrir_turno(100.0)
    procesar_venta([{"codigo": "222", "cantidad": 1}], 50.0)
    c2 = cerrar_turno(130.0)
    assert c2["diferencia"] == Decimal("5.00")

    cortes = listar_cortes()
    assert len(cortes) == 2
    assert cortes[0]["id"] == c2["id"]
    assert cortes[1]["id"] == c1["id"]


def test_cerrar_sin_turno_abierto():
    with pytest.raises(NoHayTurnoAbierto):
        cerrar_turno(0)


def test_corte_excluye_ventas_canceladas():
    agregar_producto("111", "Coca Cola", 15.0, 20.0, 10)
    abrir_turno(100.0)
    t1 = procesar_venta([{"codigo": "111", "cantidad": 2}], 50.0)  # $40.00
    procesar_venta([{"codigo": "111", "cantidad": 1}], 20.0)  # $20.00

    cancelar_venta(t1["id_venta"], motivo="Error de cobro")

    resumen = resumen_turno_actual()
    assert resumen["num_tickets"] == 1
    assert resumen["total_ventas"] == Decimal("20.00")
    assert resumen["efectivo_esperado"] == Decimal("120.00")
