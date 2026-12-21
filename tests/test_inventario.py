from core.caja import abrir_turno
from core.inventario import listar_movimientos, registrar_movimiento
from core.productos import agregar_producto, buscar_por_codigo
from core.ventas import procesar_venta


def test_registrar_movimiento_crea_bitacora():
    agregar_producto("100", "Agua 1L", 6.0, 12.0, 10)
    registrar_movimiento("100", 5, tipo="entrada", motivo="Surtido")
    registrar_movimiento("100", -3, tipo="salida", motivo="Merma")

    assert buscar_por_codigo("100")["stock"] == 12
    movs = listar_movimientos("100")
    assert len(movs) == 2
    assert movs[0]["tipo"] == "salida"
    assert movs[0]["stock_resultante"] == 12
    assert movs[1]["tipo"] == "entrada"
    assert movs[1]["stock_resultante"] == 15


def test_venta_registra_movimiento_en_bitacora():
    agregar_producto("200", "Leche", 18.0, 26.0, 8)
    abrir_turno(100.0)
    ticket = procesar_venta([{"codigo": "200", "cantidad": 2}], 60.0)

    movs = listar_movimientos("200")
    assert len(movs) == 1
    assert movs[0]["tipo"] == "venta"
    assert movs[0]["cantidad"] == -2
    assert movs[0]["motivo"] == f"Ticket #{ticket['id_venta']}"
    assert movs[0]["stock_resultante"] == 6
