"""Procesamiento y consulta de ventas."""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from core.cantidades import a_cantidad, a_milesimas, formatear_cantidad
from core.db import conectar
from core.dinero import a_centavos, a_pesos
from core.errores import (
    EfectivoInsuficiente,
    ProductoNoEncontrado,
    StockInsuficiente,
    TurnoRequerido,
)
from core.inventario import registrar_movimiento_en_conexion


def _siguiente_folio(conexion) -> str:
    """Genera un folio consecutivo de 6 dígitos (ej. 000001)."""
    fila = conexion.execute("SELECT COALESCE(MAX(id), 0) + 1 AS siguiente FROM ventas").fetchone()
    return f"{int(fila['siguiente']):06d}"


def _calcular_subtotal_centavos(precio_centavos: int, cantidad_milesimas: int) -> int:
    """Calcula el subtotal en centavos redondeando con ROUND_HALF_UP."""
    subtotal = (Decimal(precio_centavos) * Decimal(cantidad_milesimas)) / Decimal(1000)
    return int(subtotal.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cargar_ventas(
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    turno_id: int | None = None,
    incluir_canceladas: bool = False,
) -> list[dict]:
    """Devuelve el historial de ventas y sus renglones en una sola consulta (sin N+1)."""
    condiciones = []
    params: list = []
    if not incluir_canceladas:
        condiciones.append("v.estado = 'activa'")
    if fecha_inicio:
        condiciones.append("v.fecha >= ?")
        params.append(fecha_inicio)
    if fecha_fin:
        condiciones.append("v.fecha <= ?")
        params.append(fecha_fin)
    if turno_id is not None:
        condiciones.append("v.turno_id = ?")
        params.append(int(turno_id))

    where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    sql = f"""
        SELECT
            v.id AS venta_pk,
            v.id_venta,
            v.fecha,
            v.total,
            v.efectivo,
            v.cambio,
            v.turno_id,
            v.estado,
            v.fecha_cancelacion,
            v.motivo_cancelacion,
            d.codigo,
            d.nombre,
            d.cantidad,
            d.precio_unitario,
            d.costo_unitario,
            d.subtotal
        FROM ventas v
        LEFT JOIN detalle_venta d ON d.venta_id = v.id
        {where}
        ORDER BY v.id ASC, d.id ASC
    """

    with conectar() as conexion:
        filas = conexion.execute(sql, params).fetchall()

    ventas_por_id: dict[int, dict] = {}
    for f in filas:
        pk = int(f["venta_pk"])
        if pk not in ventas_por_id:
            ventas_por_id[pk] = {
                "id_venta": f["id_venta"],
                "fecha": f["fecha"],
                "total": a_pesos(f["total"]),
                "efectivo": a_pesos(f["efectivo"]),
                "cambio": a_pesos(f["cambio"]),
                "turno_id": f["turno_id"],
                "estado": f["estado"],
                "fecha_cancelacion": f["fecha_cancelacion"],
                "motivo_cancelacion": f["motivo_cancelacion"],
                "productos": [],
            }
        if f["codigo"] is not None:
            ventas_por_id[pk]["productos"].append(
                {
                    "codigo": f["codigo"],
                    "nombre": f["nombre"],
                    "cantidad": a_cantidad(f["cantidad"]),
                    "precio": a_pesos(f["precio_unitario"]),
                    "costo": a_pesos(f["costo_unitario"]),
                    "importe": a_pesos(f["subtotal"]),
                }
            )

    return list(ventas_por_id.values())


def procesar_venta(items_venta: list[dict], efectivo=0) -> dict:
    """Registra la venta, descuenta stock y guarda bitácora en una sola transacción."""
    if not items_venta:
        raise ValueError("El carrito está vacío.")

    pago_centavos = a_centavos(efectivo)
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with conectar() as conexion:
        cantidades: dict[str, int] = {}
        detalles: list[dict] = []
        total_centavos = 0

        for item in items_venta:
            codigo = str(item.get("codigo", "")).strip()
            cantidad_milesimas = a_milesimas(item.get("cantidad", 0))
            usar_mayoreo = bool(item.get("mayoreo", item.get("usar_mayoreo", False)))

            if cantidad_milesimas <= 0:
                raise ValueError("La cantidad debe ser mayor a 0.")

            if codigo == "VARIOS":
                precio_centavos = a_centavos(item.get("precio", item.get("precio_venta", 0)))
                if precio_centavos <= 0:
                    raise ValueError("El precio no puede ser menor o igual a cero.")
                costo_centavos = 0
                nombre = str(item.get("nombre", "ARTICULO VARIOS")).strip() or "ARTICULO VARIOS"
            else:
                producto = conexion.execute(
                    """
                    SELECT codigo, nombre, precio_compra, precio_venta, precio_mayoreo,
                           stock, a_granel
                    FROM productos
                    WHERE codigo = ? AND activo = 1
                    """,
                    (codigo,),
                ).fetchone()
                if producto is None:
                    raise ProductoNoEncontrado(f"El producto con código '{codigo}' ya no existe.")

                if not bool(producto["a_granel"]) and cantidad_milesimas % 1000 != 0:
                    raise ValueError(
                        f"El producto '{producto['nombre']}' no se vende a granel; "
                        "la cantidad debe ser entera."
                    )

                mayoreo_centavos = int(producto["precio_mayoreo"])
                if usar_mayoreo and mayoreo_centavos > 0:
                    precio_centavos = mayoreo_centavos
                else:
                    precio_centavos = int(producto["precio_venta"])

                costo_centavos = int(producto["precio_compra"])
                nombre = producto["nombre"]
                cantidades[codigo] = cantidades.get(codigo, 0) + cantidad_milesimas

            subtotal_centavos = _calcular_subtotal_centavos(precio_centavos, cantidad_milesimas)
            total_centavos += subtotal_centavos
            detalles.append(
                {
                    "codigo": codigo,
                    "nombre": nombre,
                    "cantidad_milesimas": cantidad_milesimas,
                    "precio_centavos": precio_centavos,
                    "costo_centavos": costo_centavos,
                    "subtotal_centavos": subtotal_centavos,
                }
            )

        for codigo, cantidad_total in cantidades.items():
            producto = conexion.execute(
                "SELECT nombre, stock FROM productos WHERE codigo = ?",
                (codigo,),
            ).fetchone()
            if int(producto["stock"]) < cantidad_total:
                disponible = formatear_cantidad(a_cantidad(producto["stock"]))
                raise StockInsuficiente(
                    f"Stock insuficiente para '{producto['nombre']}'. Disponible: {disponible}."
                )

        if pago_centavos < total_centavos:
            raise EfectivoInsuficiente("El efectivo es insuficiente.")

        fila_turno = conexion.execute(
            "SELECT id FROM turnos_caja WHERE estado = 'abierto' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if fila_turno is None:
            raise TurnoRequerido("Debes abrir un turno de caja antes de registrar una venta.")
        turno_id = int(fila_turno["id"])

        cambio_centavos = pago_centavos - total_centavos
        id_venta = _siguiente_folio(conexion)

        cursor = conexion.execute(
            """
            INSERT INTO ventas (id_venta, fecha, total, efectivo, cambio, turno_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_venta, fecha, total_centavos, pago_centavos, cambio_centavos, turno_id),
        )
        venta_id = cursor.lastrowid

        for d in detalles:
            conexion.execute(
                """
                INSERT INTO detalle_venta (
                    venta_id, codigo, nombre, cantidad,
                    precio_unitario, costo_unitario, subtotal
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    venta_id,
                    d["codigo"],
                    d["nombre"],
                    d["cantidad_milesimas"],
                    d["precio_centavos"],
                    d["costo_centavos"],
                    d["subtotal_centavos"],
                ),
            )

        for codigo, cantidad_total in cantidades.items():
            registrar_movimiento_en_conexion(
                conexion,
                codigo,
                a_cantidad(-cantidad_total),
                tipo="venta",
                motivo=f"Ticket #{id_venta}",
            )

    return {
        "id_venta": id_venta,
        "fecha": fecha,
        "total": a_pesos(total_centavos),
        "efectivo": a_pesos(pago_centavos),
        "cambio": a_pesos(cambio_centavos),
        "estado": "activa",
        "productos": [
            {
                "codigo": d["codigo"],
                "nombre": d["nombre"],
                "cantidad": a_cantidad(d["cantidad_milesimas"]),
                "precio": a_pesos(d["precio_centavos"]),
                "importe": a_pesos(d["subtotal_centavos"]),
            }
            for d in detalles
        ],
        "turno_id": turno_id,
    }


def cancelar_venta(id_venta: str, motivo: str = "") -> dict:
    """Cancela una venta activa y devuelve su stock al inventario en una sola transacción."""
    folio = str(id_venta).strip()
    motivo_limpio = str(motivo).strip()
    fecha_cancelacion = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with conectar() as conexion:
        venta = conexion.execute(
            "SELECT id, id_venta, total, estado FROM ventas WHERE id_venta = ?",
            (folio,),
        ).fetchone()
        if venta is None:
            raise ValueError(f"No se encontró la venta '{folio}'.")
        if venta["estado"] == "cancelada":
            raise ValueError(f"La venta #{folio} ya está cancelada.")

        venta_pk = int(venta["id"])
        conexion.execute(
            """
            UPDATE ventas
            SET estado = 'cancelada', fecha_cancelacion = ?, motivo_cancelacion = ?
            WHERE id = ?
            """,
            (fecha_cancelacion, motivo_limpio, venta_pk),
        )

        renglones = conexion.execute(
            """
            SELECT codigo, cantidad
            FROM detalle_venta
            WHERE venta_id = ? AND codigo != 'VARIOS'
            """,
            (venta_pk,),
        ).fetchall()

        cantidades: dict[str, int] = {}
        for r in renglones:
            cod = r["codigo"]
            cantidades[cod] = cantidades.get(cod, 0) + int(r["cantidad"])

        motivo_mov = f"Cancelación Ticket #{folio}"
        if motivo_limpio:
            motivo_mov = f"{motivo_mov} ({motivo_limpio})"

        for codigo, cantidad_total in cantidades.items():
            registrar_movimiento_en_conexion(
                conexion,
                codigo,
                a_cantidad(cantidad_total),
                tipo="cancelacion",
                motivo=motivo_mov,
            )

    return {
        "id_venta": venta["id_venta"],
        "estado": "cancelada",
        "fecha_cancelacion": fecha_cancelacion,
        "motivo_cancelacion": motivo_limpio,
        "total": a_pesos(venta["total"]),
    }
