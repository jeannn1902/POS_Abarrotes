"""Generación de reportes: inventario en CSV y textos imprimibles."""

import csv
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from core.cantidades import formatear_cantidad, parse_cantidad

CARPETA_REPORTES = Path("reportes")
ANCHO = 42


def _texto_para_excel(valor: str) -> str:
    """Evita que Excel convierta códigos a notación científica o ejecute fórmulas."""
    texto = str(valor)
    if texto.isdigit():
        return f'="{texto}"'
    if texto.startswith(("=", "+", "-", "@")):
        return f"'{texto}"
    return texto


def exportar_inventario_csv(productos: list[dict], ruta: Path | str, minimo: int) -> Path:
    """Guarda el inventario en un CSV que Excel abre con acentos correctos."""
    ruta = Path(ruta)
    with ruta.open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(
            ["Código", "Descripción", "Costo", "Precio venta", "Existencia", "Inv. mínimo"]
        )
        for p in productos:
            escritor.writerow(
                [
                    _texto_para_excel(p["codigo"]),
                    _texto_para_excel(p["nombre"]),
                    f"{p['precio_compra']:.2f}",
                    f"{p['precio_venta']:.2f}",
                    formatear_cantidad(p["stock"]),
                    minimo,
                ]
            )
    return ruta


def _renglon(etiqueta: str, importe: Decimal) -> str:
    return f"{etiqueta:<28}{f'${importe:,.2f}':>14}"


def formatear_inventario(productos: list[dict]) -> str:
    costo = sum(
        (p["precio_compra"] * parse_cantidad(p["stock"]) for p in productos),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    lineas = ["REPORTE DE INVENTARIO".center(ANCHO), f"{datetime.now():%Y-%m-%d %H:%M}", ""]
    lineas.append(f"{'DESCRIPCION':<22}{'EXIST':>8}{'COSTO':>12}")
    lineas.append("-" * ANCHO)
    for p in productos:
        exist_txt = formatear_cantidad(p["stock"])
        lineas.append(f"{p['nombre'][:21]:<22}{exist_txt:>8}{p['precio_compra']:>12.2f}")
    lineas.append("-" * ANCHO)
    lineas.append(_renglon("Costo del inventario:", costo))
    return "\n".join(lineas) + "\n"


def formatear_corte(resumen: dict, contado: Decimal | None = None) -> str:
    """Texto del corte a partir de lo que devuelve resumen_turno_actual()."""
    turno = resumen["turno"]
    lineas = [
        "=" * ANCHO,
        "CORTE DE CAJA".center(ANCHO),
        "=" * ANCHO,
        f"Turno:    #{turno['id']}",
        f"Apertura: {turno['fecha_apertura']}",
        f"Impreso:  {datetime.now():%Y-%m-%d %H:%M:%S}",
        "-" * ANCHO,
        _renglon("Fondo inicial:", turno["fondo_inicial"]),
        _renglon("Ventas en efectivo (+):", resumen["total_ventas"]),
        _renglon("Entradas (+):", resumen["total_entradas"]),
        _renglon("Salidas (-):", resumen["total_salidas"]),
        "-" * ANCHO,
        _renglon("Efectivo esperado:", resumen["efectivo_esperado"]),
    ]
    if contado is not None:
        lineas.append(_renglon("Efectivo contado:", contado))
        lineas.append(_renglon("Diferencia:", contado - resumen["efectivo_esperado"]))
    lineas.append(f"Tickets cobrados: {resumen['num_tickets']}")
    lineas.append("=" * ANCHO)
    return "\n".join(lineas) + "\n"


def guardar_reporte(texto: str, nombre: str, carpeta: Path | str = CARPETA_REPORTES) -> Path:
    directorio = Path(carpeta)
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / f"{nombre}_{datetime.now():%Y%m%d_%H%M%S}.txt"
    ruta.write_text(texto, encoding="utf-8")
    return ruta
