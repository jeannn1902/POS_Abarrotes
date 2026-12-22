from decimal import Decimal

from core.caja import abrir_turno, registrar_movimiento_caja, resumen_turno_actual
from core.exportar import exportar_inventario_csv, formatear_corte
from core.productos import agregar_producto, obtener_todos_los_productos


def test_csv_conserva_codigos_y_neutraliza_formulas(tmp_path):
    agregar_producto("00123", "=SUMA(A1)", 1, 2, 3)
    ruta = exportar_inventario_csv(obtener_todos_los_productos(), tmp_path / "inv.csv", 5)
    texto = ruta.read_text(encoding="utf-8-sig")
    assert '"=""00123"""' in texto
    assert "'=SUMA(A1)" in texto


def test_corte_muestra_esperado_y_diferencia():
    abrir_turno(500)
    registrar_movimiento_caja("salida", 100, "Proveedor")
    texto = formatear_corte(resumen_turno_actual(), contado=Decimal("390.00"))
    assert "$400.00" in texto
    assert "$-10.00" in texto
