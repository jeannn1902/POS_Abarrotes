"""Reportes de utilidad bruta y rentabilidad por producto."""

from decimal import ROUND_HALF_UP, Decimal

from core.cantidades import a_cantidad
from core.db import conectar
from core.dinero import a_pesos


def _construir_filtros(
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    turno_id: int | None = None,
) -> tuple[str, list]:
    condiciones = ["v.estado = 'activa'"]
    params: list = []

    if fecha_inicio:
        condiciones.append("v.fecha >= ?")
        params.append(fecha_inicio)

    if fecha_fin:
        condiciones.append("v.fecha <= ?")
        params.append(fecha_fin)

    if turno_id is not None:
        condiciones.append("v.turno_id = ?")
        params.append(int(turno_id))

    return f"WHERE {' AND '.join(condiciones)}", params


def _costo_a_centavos(costo_milicentavos: int) -> int:
    """Convierte (cantidad_milesimas * costo_centavos) a centavos enteros."""
    valor = Decimal(int(costo_milicentavos)) / Decimal(1000)
    return int(valor.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _calcular_margen(utilidad: Decimal, ventas: Decimal) -> Decimal:
    if ventas <= Decimal("0.00"):
        return Decimal("0.00")

    return ((utilidad / ventas) * Decimal("100")).quantize(Decimal("0.01"))


def resumen_utilidad(
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    turno_id: int | None = None,
) -> dict:
    """Calcula ventas netas, costo, utilidad bruta y margen porcentual."""
    where, params = _construir_filtros(fecha_inicio, fecha_fin, turno_id)
    sql = f"""
        SELECT
            COALESCE(SUM(d.subtotal), 0) AS ventas_centavos,
            COALESCE(SUM(d.cantidad * d.costo_unitario), 0) AS costo_milicentavos,
            COUNT(DISTINCT v.id) AS num_tickets
        FROM ventas v
        LEFT JOIN detalle_venta d ON d.venta_id = v.id
        {where}
    """

    with conectar() as conexion:
        fila = conexion.execute(sql, params).fetchone()

    ventas_netas = a_pesos(fila["ventas_centavos"])
    costo_total = a_pesos(_costo_a_centavos(fila["costo_milicentavos"]))
    utilidad_bruta = ventas_netas - costo_total
    margen_pct = _calcular_margen(utilidad_bruta, ventas_netas)

    return {
        "ventas_netas": ventas_netas,
        "costo_total": costo_total,
        "utilidad_bruta": utilidad_bruta,
        "margen_pct": margen_pct,
        "num_tickets": int(fila["num_tickets"]),
    }


def utilidad_por_producto(
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    turno_id: int | None = None,
) -> list[dict]:
    """Devuelve la ganancia agrupada por producto, ordenada de mayor a menor utilidad."""
    where, params = _construir_filtros(fecha_inicio, fecha_fin, turno_id)
    sql = f"""
        SELECT
            d.codigo,
            d.nombre,
            SUM(d.cantidad) AS cantidad,
            SUM(d.subtotal) AS ingreso_centavos,
            SUM(d.cantidad * d.costo_unitario) AS costo_milicentavos
        FROM ventas v
        INNER JOIN detalle_venta d ON d.venta_id = v.id
        {where}
        GROUP BY d.codigo, d.nombre
        ORDER BY
            (SUM(d.subtotal) * 1000 - SUM(d.cantidad * d.costo_unitario)) DESC,
            d.nombre ASC
    """

    with conectar() as conexion:
        filas = conexion.execute(sql, params).fetchall()

    resultados: list[dict] = []

    for f in filas:
        ingreso = a_pesos(f["ingreso_centavos"])
        costo = a_pesos(_costo_a_centavos(f["costo_milicentavos"]))
        utilidad = ingreso - costo
        resultados.append(
            {
                "codigo": f["codigo"],
                "nombre": f["nombre"],
                "cantidad": a_cantidad(f["cantidad"]),
                "ingreso": ingreso,
                "costo": costo,
                "utilidad": utilidad,
                "margen_pct": _calcular_margen(utilidad, ingreso),
            }
        )

    return resultados
