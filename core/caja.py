"""Gestión de turnos, movimientos de efectivo y corte de caja real."""

from datetime import datetime
from decimal import Decimal

from core.db import conectar
from core.dinero import a_centavos, a_pesos
from core.errores import NoHayTurnoAbierto, TurnoYaAbierto
from core.ventas import cargar_ventas


def _fila_a_turno(fila) -> dict | None:
    """Convierte una fila de turnos_caja a un diccionario con importes Decimal."""
    if fila is None:
        return None
    return {
        "id": int(fila["id"]),
        "fecha_apertura": fila["fecha_apertura"],
        "fondo_inicial": a_pesos(fila["fondo_inicial"]),
        "fecha_cierre": fila["fecha_cierre"],
        "total_ventas": a_pesos(fila["total_ventas"]),
        "num_tickets": int(fila["num_tickets"]),
        "efectivo_esperado": (
            a_pesos(fila["efectivo_esperado"]) if fila["efectivo_esperado"] is not None else None
        ),
        "efectivo_contado": (
            a_pesos(fila["efectivo_contado"]) if fila["efectivo_contado"] is not None else None
        ),
        "diferencia": a_pesos(fila["diferencia"]) if fila["diferencia"] is not None else None,
        "notas": fila["notas"],
        "estado": fila["estado"],
    }


def _fila_a_movimiento(fila) -> dict:
    """Convierte una fila de movimientos_caja a un diccionario con monto Decimal."""
    return {
        "id": int(fila["id"]),
        "turno_id": int(fila["turno_id"]),
        "tipo": fila["tipo"],
        "monto": a_pesos(fila["monto"]),
        "motivo": fila["motivo"],
        "fecha": fila["fecha"],
    }


def obtener_turno_actual() -> dict | None:
    """Devuelve el turno abierto actualmente o None si no hay ninguno."""
    with conectar() as conexion:
        fila = conexion.execute(
            "SELECT * FROM turnos_caja WHERE estado = 'abierto' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return _fila_a_turno(fila)


def abrir_turno(fondo_inicial=0, notas: str = "") -> dict:
    """Abre un nuevo turno de caja con el fondo inicial indicado."""
    fondo_centavos = a_centavos(fondo_inicial)
    if fondo_centavos < 0:
        raise ValueError("El fondo inicial no puede ser negativo.")

    if obtener_turno_actual() is not None:
        raise TurnoYaAbierto("Ya hay un turno de caja abierto. Ciérralo antes de abrir otro.")

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            INSERT INTO turnos_caja (fecha_apertura, fondo_inicial, notas, estado)
            VALUES (?, ?, ?, 'abierto')
            """,
            (fecha, fondo_centavos, str(notas).strip()),
        )
        fila = conexion.execute(
            "SELECT * FROM turnos_caja WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return _fila_a_turno(fila)


def registrar_movimiento_caja(tipo: str, monto, motivo: str = "") -> dict:
    """Registra una entrada o salida manual de efectivo en el turno abierto."""
    turno = obtener_turno_actual()
    if turno is None:
        raise NoHayTurnoAbierto("Debes abrir un turno de caja antes de registrar movimientos.")

    tipo_limpio = str(tipo).strip().lower()
    if tipo_limpio not in ("entrada", "salida"):
        raise ValueError("El tipo de movimiento debe ser 'entrada' o 'salida'.")

    monto_centavos = a_centavos(monto)
    if monto_centavos <= 0:
        raise ValueError("El monto del movimiento debe ser mayor a cero.")

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with conectar() as conexion:
        cursor = conexion.execute(
            """
            INSERT INTO movimientos_caja (turno_id, tipo, monto, motivo, fecha)
            VALUES (?, ?, ?, ?, ?)
            """,
            (turno["id"], tipo_limpio, monto_centavos, str(motivo).strip(), fecha),
        )
        fila = conexion.execute(
            "SELECT * FROM movimientos_caja WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return _fila_a_movimiento(fila)


def listar_movimientos_caja(turno_id: int | None = None) -> list[dict]:
    """Devuelve los movimientos de efectivo del turno indicado o del turno abierto."""
    if turno_id is None:
        turno = obtener_turno_actual()
        if turno is None:
            return []
        turno_id = turno["id"]

    with conectar() as conexion:
        filas = conexion.execute(
            """
            SELECT * FROM movimientos_caja
            WHERE turno_id = ?
            ORDER BY id ASC
            """,
            (int(turno_id),),
        ).fetchall()
    return [_fila_a_movimiento(fila) for fila in filas]


def resumen_turno_actual() -> dict | None:
    """Calcula ventas, movimientos y efectivo esperado del turno abierto."""
    turno = obtener_turno_actual()
    if turno is None:
        return None

    ventas = cargar_ventas(turno_id=turno["id"])
    total_ventas = sum((v["total"] for v in ventas), Decimal("0.00"))
    num_tickets = len(ventas)
    ticket_promedio = (total_ventas / num_tickets) if num_tickets > 0 else Decimal("0.00")

    movimientos = listar_movimientos_caja(turno_id=turno["id"])
    total_entradas = sum(
        (m["monto"] for m in movimientos if m["tipo"] == "entrada"),
        Decimal("0.00"),
    )
    total_salidas = sum(
        (m["monto"] for m in movimientos if m["tipo"] == "salida"),
        Decimal("0.00"),
    )
    efectivo_esperado = turno["fondo_inicial"] + total_ventas + total_entradas - total_salidas

    return {
        "turno": turno,
        "ventas": ventas,
        "movimientos": movimientos,
        "total_entradas": total_entradas,
        "total_salidas": total_salidas,
        "num_tickets": num_tickets,
        "total_ventas": total_ventas,
        "ticket_promedio": ticket_promedio.quantize(Decimal("0.01")),
        "efectivo_esperado": efectivo_esperado,
    }


def cerrar_turno(efectivo_contado, notas: str = "") -> dict:
    """Cierra el turno abierto calculando sobrante o faltante real."""
    resumen = resumen_turno_actual()
    if resumen is None:
        raise NoHayTurnoAbierto("No hay un turno de caja abierto para cerrar.")

    contado_centavos = a_centavos(efectivo_contado)
    if contado_centavos < 0:
        raise ValueError("El efectivo contado no puede ser negativo.")

    turno = resumen["turno"]
    total_centavos = a_centavos(resumen["total_ventas"])
    esperado_centavos = a_centavos(resumen["efectivo_esperado"])
    diferencia_centavos = contado_centavos - esperado_centavos
    fecha_cierre = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    notas_finales = str(notas).strip() or turno["notas"]

    with conectar() as conexion:
        conexion.execute(
            """
            UPDATE turnos_caja
            SET fecha_cierre = ?,
                total_ventas = ?,
                num_tickets = ?,
                efectivo_esperado = ?,
                efectivo_contado = ?,
                diferencia = ?,
                notas = ?,
                estado = 'cerrado'
            WHERE id = ?
            """,
            (
                fecha_cierre,
                total_centavos,
                resumen["num_tickets"],
                esperado_centavos,
                contado_centavos,
                diferencia_centavos,
                notas_finales,
                turno["id"],
            ),
        )
        fila = conexion.execute(
            "SELECT * FROM turnos_caja WHERE id = ?", (turno["id"],)
        ).fetchone()
    return _fila_a_turno(fila)


def listar_cortes(limite: int = 50) -> list[dict]:
    """Devuelve el historial de turnos cerrados más recientes."""
    with conectar() as conexion:
        filas = conexion.execute(
            """
            SELECT * FROM turnos_caja
            WHERE estado = 'cerrado'
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limite),),
        ).fetchall()
    return [_fila_a_turno(fila) for fila in filas]
