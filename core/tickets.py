"""Formateo, guardado e impresión básica de tickets de venta en texto plano."""

import os
from decimal import Decimal
from pathlib import Path

from core.dinero import parse_pesos

CARPETA_TICKETS = Path("tickets")
ANCHO_TICKET = 42


def formatear_ticket(ticket: dict, nombre_negocio: str = "POS ABARROTES") -> str:
    """Genera el texto plano listo para archivo .txt o impresora térmica."""
    folio = str(ticket.get("id_venta", "000000"))
    fecha = str(ticket.get("fecha", ""))
    total = parse_pesos(ticket.get("total", 0))
    efectivo = parse_pesos(ticket.get("efectivo", 0))
    cambio = parse_pesos(ticket.get("cambio", 0))
    productos = ticket.get("productos", ticket.get("items", ticket.get("carrito", [])))

    sep_doble = "=" * ANCHO_TICKET
    sep_simple = "-" * ANCHO_TICKET

    lineas = [
        sep_doble,
        nombre_negocio.center(ANCHO_TICKET),
        sep_doble,
        f"TICKET: #{folio}",
        f"FECHA:  {fecha}",
        sep_simple,
        f"{'CANT':<5} {'DESCRIPCION':<25} {'IMPORTE':>10}",
        sep_simple,
    ]

    for item in productos:
        cantidad = int(item.get("cantidad", 1))
        nombre = str(item.get("nombre", "ARTICULO"))[:25]
        precio = parse_pesos(item.get("precio", item.get("precio_venta", 0)))
        importe = parse_pesos(item.get("importe", precio * Decimal(cantidad)))
        lineas.append(f"{cantidad:<5} {nombre:<25} ${importe:>9.2f}")

    lineas.extend(
        [
            sep_simple,
            f"{'TOTAL:':<30} ${total:>10.2f}",
            f"{'EFECTIVO:':<30} ${efectivo:>10.2f}",
            f"{'CAMBIO:':<30} ${cambio:>10.2f}",
            sep_doble,
            "¡Gracias por su compra!".center(ANCHO_TICKET),
            sep_doble,
        ]
    )
    return "\n".join(lineas) + "\n"


def guardar_ticket_txt(
    ticket: dict,
    carpeta: Path | str = CARPETA_TICKETS,
    nombre_negocio: str = "POS ABARROTES",
) -> Path:
    """Guarda el ticket en un archivo .txt y devuelve su ruta."""
    directorio = Path(carpeta)
    directorio.mkdir(parents=True, exist_ok=True)

    folio = str(ticket.get("id_venta", "000000")).strip()
    ruta = directorio / f"ticket_{folio}.txt"
    contenido = formatear_ticket(ticket, nombre_negocio=nombre_negocio)
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def imprimir_ticket_windows(ruta_archivo: Path | str) -> None:
    """Envía el archivo .txt a la impresora predeterminada en Windows."""
    ruta = Path(ruta_archivo)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo de ticket: {ruta}")
    os.startfile(str(ruta.resolve()), "print")
