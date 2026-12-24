"""Importación transaccional de departamentos y productos desde Abarrotes PDV."""

from decimal import Decimal

from core.cantidades import a_milesimas
from core.config import UMBRAL_STOCK_BAJO
from core.db import conectar
from core.dinero import a_centavos, parse_pesos


def decodificar_texto(valor) -> str:
    """Normaliza cadenas o bytes en codificación Windows (cp1252)."""
    if valor is None:
        return ""
    if isinstance(valor, bytes):
        return valor.decode("cp1252", errors="replace").strip()
    return str(valor).strip()


def _parse_stock_milesimas(valor, a_granel: bool, por_defecto=0) -> int:
    """Convierte existencia o mínimo a milésimas enteras."""
    if valor is None or str(valor).strip() == "":
        return a_milesimas(por_defecto)
    milesimas = a_milesimas(valor)
    if milesimas < 0:
        raise ValueError("La cantidad no puede ser negativa.")
    if not a_granel and milesimas % 1000 != 0:
        raise ValueError("Producto por pieza con existencia decimal.")
    return milesimas


def _validar_y_convertir_producto(fila: dict) -> dict:
    codigo = decodificar_texto(fila.get("CODIGO"))
    nombre = decodificar_texto(fila.get("DESCRIPCION"))
    if not codigo:
        raise ValueError("Código vacío.")
    if not nombre:
        raise ValueError(f"Producto '{codigo}' sin descripción.")

    tventa = decodificar_texto(fila.get("TVENTA")).upper()
    a_granel = tventa == "D"

    compra = parse_pesos(fila.get("PCOSTO") or 0)
    venta = parse_pesos(fila.get("PVENTA") or 0)
    mayoreo = parse_pesos(fila.get("MAYOREO") or 0)
    if compra < Decimal("0.00") or venta < Decimal("0.00") or mayoreo < Decimal("0.00"):
        raise ValueError("Los precios no pueden ser negativos.")

    stock_milesimas = _parse_stock_milesimas(fila.get("DINVENTARIO"), a_granel=a_granel)
    minimo_raw = fila.get("DINVMINIMO")
    if minimo_raw is None or str(minimo_raw).strip() == "":
        stock_minimo_milesimas = a_milesimas(UMBRAL_STOCK_BAJO)
    else:
        stock_minimo_milesimas = max(0, a_milesimas(minimo_raw))

    dept_origen = fila.get("DEPT")
    dept_origen_id = int(dept_origen) if dept_origen not in (None, "") else None

    return {
        "codigo": codigo,
        "nombre": nombre,
        "precio_compra": a_centavos(compra),
        "precio_venta": a_centavos(venta),
        "precio_mayoreo": a_centavos(mayoreo),
        "stock": stock_milesimas,
        "stock_minimo": stock_minimo_milesimas,
        "a_granel": 1 if a_granel else 0,
        "dept_origen_id": dept_origen_id,
    }


def _crear_respaldo_seguro() -> str | None:
    """Crea un respaldo antes de importar si existe el módulo core.respaldos."""
    try:
        from core.respaldos import crear_respaldo
    except ImportError:
        return None
    ruta = crear_respaldo(motivo="pre_importacion")
    return str(ruta) if ruta is not None else None


def importar_catalogo(
    departamentos_origen: list[dict],
    productos_origen: list[dict],
    actualizar: bool = False,
    hacer_respaldo: bool = True,
    modo_prueba: bool = False,
) -> dict:
    """Valida, convierte e importa departamentos y productos en una sola transacción.

    Args:
        departamentos_origen: Filas con claves ``ID`` y ``NOMBRE``.
        productos_origen: Filas con claves de la tabla ``PRODUCTOS``.
        actualizar: Si es True, sobrescribe productos existentes con el mismo código.
        hacer_respaldo: Si es True y no es modo_prueba, respalda la BD antes de escribir.
        modo_prueba: Si es True, valida y calcula el resumen sin persistir cambios.
    """
    respaldo_ruta = None
    if hacer_respaldo and not modo_prueba:
        respaldo_ruta = _crear_respaldo_seguro()

    reporte = {
        "modo_prueba": modo_prueba,
        "respaldo": respaldo_ruta,
        "departamentos_creados": 0,
        "insertados": 0,
        "actualizados": 0,
        "omitidos": [],
        "errores": [],
    }

    mapa_dep_origen_a_sqlite: dict[int, int] = {}

    with conectar() as conexion:
        # 1. Departamentos
        for dep in departamentos_origen:
            nombre = decodificar_texto(dep.get("NOMBRE"))
            if not nombre or dep.get("ID") in (None, ""):
                continue
            origen_id = int(dep["ID"])
            existente = conexion.execute(
                "SELECT id FROM departamentos WHERE nombre = ? COLLATE NOCASE",
                (nombre,),
            ).fetchone()
            if existente is not None:
                dep_sqlite_id = int(existente["id"])
                conexion.execute(
                    "UPDATE departamentos SET activo = 1 WHERE id = ?",
                    (dep_sqlite_id,),
                )
            else:
                cursor = conexion.execute(
                    "INSERT INTO departamentos (nombre, activo) VALUES (?, 1)",
                    (nombre,),
                )
                dep_sqlite_id = int(cursor.lastrowid)
                reporte["departamentos_creados"] += 1
            mapa_dep_origen_a_sqlite[origen_id] = dep_sqlite_id

        # 2. Productos
        for idx, fila in enumerate(productos_origen, start=1):
            try:
                p = _validar_y_convertir_producto(fila)
            except (ValueError, TypeError) as err:
                codigo_ref = decodificar_texto(fila.get("CODIGO")) or f"fila #{idx}"
                reporte["errores"].append(f"{codigo_ref}: {err}")
                continue

            dep_sqlite_id = (
                mapa_dep_origen_a_sqlite.get(p["dept_origen_id"])
                if p["dept_origen_id"] is not None
                else None
            )

            existente = conexion.execute(
                "SELECT codigo FROM productos WHERE codigo = ?",
                (p["codigo"],),
            ).fetchone()

            if existente is not None:
                if not actualizar:
                    reporte["omitidos"].append(p["codigo"])
                    continue
                conexion.execute(
                    """
                    UPDATE productos
                    SET nombre = ?, precio_compra = ?, precio_venta = ?,
                        precio_mayoreo = ?, stock = ?, stock_minimo = ?,
                        departamento_id = ?, a_granel = ?, activo = 1
                    WHERE codigo = ?
                    """,
                    (
                        p["nombre"],
                        p["precio_compra"],
                        p["precio_venta"],
                        p["precio_mayoreo"],
                        p["stock"],
                        p["stock_minimo"],
                        dep_sqlite_id,
                        p["a_granel"],
                        p["codigo"],
                    ),
                )
                reporte["actualizados"] += 1
            else:
                conexion.execute(
                    """
                    INSERT INTO productos (
                        codigo, nombre, precio_compra, precio_venta, precio_mayoreo,
                        stock, stock_minimo, departamento_id, a_granel, activo
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        p["codigo"],
                        p["nombre"],
                        p["precio_compra"],
                        p["precio_venta"],
                        p["precio_mayoreo"],
                        p["stock"],
                        p["stock_minimo"],
                        dep_sqlite_id,
                        p["a_granel"],
                    ),
                )
                reporte["insertados"] += 1

        if modo_prueba:
            conexion.rollback()

    return reporte
