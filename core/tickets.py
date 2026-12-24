"""Formateo, guardado e impresión básica de tickets de venta en texto plano."""

import os
import textwrap
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from core.cantidades import formatear_cantidad, parse_cantidad
from core.config import (
    ANCHO_TICKET,
    DIRECCION_TIENDA,
    MENSAJE_TICKET,
    NOMBRE_TIENDA,
    TELEFONO_TIENDA,
)
from core.dinero import parse_pesos

CARPETA_TICKETS = Path("tickets")


def _centrar_bloque(texto: str, ancho: int) -> list[str]:
    """Envuelve texto largo en varias líneas y las centra al ancho del ticket."""
    resultado: list[str] = []
    for parrafo in str(texto).splitlines():
        parrafo = parrafo.strip()
        if not parrafo:
            continue
        for linea in textwrap.wrap(parrafo, width=ancho):
            resultado.append(linea.center(ancho))
    return resultado


def _linea_par(etiqueta: str, valor: str, ancho: int) -> str:
    """Coloca una etiqueta a la izquierda y un valor alineado a la derecha."""
    espacio = max(1, ancho - len(etiqueta) - len(valor))
    return f"{etiqueta}{' ' * espacio}{valor}"


def formatear_ticket(
    ticket: dict,
    nombre_negocio: str = NOMBRE_TIENDA,
    direccion: str = DIRECCION_TIENDA,
    telefono: str = TELEFONO_TIENDA,
    mensaje_pie: str = MENSAJE_TICKET,
    ancho: int = ANCHO_TICKET,
) -> str:
    """Genera el texto plano listo para archivo .txt o impresora térmica."""
    ancho = max(24, int(ancho))
    folio = str(ticket.get("id_venta", "000000"))
    fecha = str(ticket.get("fecha", ""))
    total = parse_pesos(ticket.get("total", 0))
    efectivo = parse_pesos(ticket.get("efectivo", 0))
    cambio = parse_pesos(ticket.get("cambio", 0))
    productos = ticket.get("productos", ticket.get("items", ticket.get("carrito", [])))

    sep_doble = "=" * ancho
    sep_simple = "-" * ancho

    lineas = [sep_doble]
    lineas.extend(_centrar_bloque(nombre_negocio, ancho))
    if direccion:
        lineas.extend(_centrar_bloque(direccion, ancho))
    if telefono:
        lineas.extend(_centrar_bloque(f"Tel: {telefono}", ancho))
    lineas.extend(
        [
            sep_doble,
            f"TICKET: #{folio}",
            f"FECHA:  {fecha}",
            sep_simple,
        ]
    )

    for item in productos:
        cantidad = parse_cantidad(item.get("cantidad", 1))
        cantidad_txt = formatear_cantidad(cantidad)
        nombre = str(item.get("nombre", "ARTICULO")).strip()
        precio = parse_pesos(item.get("precio", item.get("precio_venta", 0)))
        importe_calculado = (precio * cantidad).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        importe = parse_pesos(item.get("importe", importe_calculado))

        for linea_nombre in textwrap.wrap(nombre, width=ancho) or ["ARTICULO"]:
            lineas.append(linea_nombre)
        detalle = f"  {cantidad_txt} x ${precio:.2f}"
        lineas.append(_linea_par(detalle, f"${importe:.2f}", ancho))

    lineas.extend(
        [
            sep_simple,
            _linea_par("TOTAL:", f"${total:.2f}", ancho),
            _linea_par("EFECTIVO:", f"${efectivo:.2f}", ancho),
            _linea_par("CAMBIO:", f"${cambio:.2f}", ancho),
            sep_doble,
        ]
    )
    if mensaje_pie:
        lineas.extend(_centrar_bloque(mensaje_pie, ancho))
        lineas.append(sep_doble)

    return "\n".join(lineas) + "\n"


def guardar_ticket_txt(
    ticket: dict,
    carpeta: Path | str = CARPETA_TICKETS,
    nombre_negocio: str = NOMBRE_TIENDA,
    direccion: str = DIRECCION_TIENDA,
    telefono: str = TELEFONO_TIENDA,
    mensaje_pie: str = MENSAJE_TICKET,
    ancho: int = ANCHO_TICKET,
) -> Path:
    """Guarda el ticket en un archivo .txt y devuelve su ruta."""
    directorio = Path(carpeta)
    directorio.mkdir(parents=True, exist_ok=True)

    folio = str(ticket.get("id_venta", "000000")).strip()
    ruta = directorio / f"ticket_{folio}.txt"
    contenido = formatear_ticket(
        ticket,
        nombre_negocio=nombre_negocio,
        direccion=direccion,
        telefono=telefono,
        mensaje_pie=mensaje_pie,
        ancho=ancho,
    )
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def imprimir_ticket_windows(ruta_archivo: Path | str) -> None:
    """Envía el archivo .txt a la impresora predeterminada en Windows."""
    ruta = Path(ruta_archivo)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo de ticket: {ruta}")
    os.startfile(str(ruta.resolve()), "print")
