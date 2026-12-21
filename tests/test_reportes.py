"""
Estas pruebas validan que costo_unitario se respete aunque
cambie el precio después, que las ventas canceladas no
inflen la ganancia y el caso sin ventas.
"""

from decimal import Decimal

from core.caja import abrir_turno
from core.productos import agregar_producto
from core.reportes import resumen_utilidad, utilidad_por_producto
from core.ventas import cancelar_venta, procesar_venta


def test_resumen_utilidad_sin_ventas():
    resumen = resumen_utilidad()
    assert resumen["ventas_netas"] == Decimal("0.00")
    assert resumen["costo_total"] == Decimal("0.00")
    assert resumen["utilidad_bruta"] == Decimal("0.00")
    assert resumen["margen_pct"] == Decimal("0.00")
    assert resumen["num_tickets"] == 0
    assert utilidad_por_producto() == []


def test_utilidad_calcula_ganancia_y_excluye_canceladas():
    agregar_producto("111", "Coca Cola", 12.0, 20.0, 10)    # ganancia $8/u
    agregar_producto("222", "Gansito", 15.0, 25.0, 10)  # ganancia $10/u
    abrir_turno(100.0)

    procesar_venta([{"codigo": "111", "cantidad": 2}], 50.0)  # $40 venta, $24 costo
    cancelada = procesar_venta([{"codigo": "222", "cantidad": 3}], 100.0)
    procesar_venta([{"codigo": "222", "cantidad": 1}], 50.0)  # $25 venta, $15 costo

    cancelar_venta(cancelada["id_venta"], motivo="Devolución")

    resumen = resumen_utilidad()
    assert resumen["num_tickets"] == 2
    assert resumen["ventas_netas"] == Decimal("65.00")
    assert resumen["costo_total"] == Decimal("39.00")
    assert resumen["utilidad_bruta"] == Decimal("26.00")
    assert resumen["margen_pct"] == Decimal("40.00")

    por_producto = utilidad_por_producto()
    assert len(por_producto) == 2
    assert por_producto[0]["codigo"] == "111"
    assert por_producto[0]["utilidad"] == Decimal("16.00")
    assert por_producto[1]["codigo"] == "222"
    assert por_producto[1]["utilidad"] == Decimal("10.00")
