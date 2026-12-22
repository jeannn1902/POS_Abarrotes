"""Piezas visuales compartidas entre pantallas."""

from tkinter import messagebox

import customtkinter as ctk

from core.tickets import imprimir_ticket_windows
from ui.tema import COLOR_SIDEBAR


def crear_banda(padre, titulo: str):
    """Franja de título de cada módulo. Devuelve (marco, etiqueta)."""
    banda = ctk.CTkFrame(padre, fg_color=COLOR_SIDEBAR, corner_radius=8)
    etiqueta = ctk.CTkLabel(banda, text=titulo, font=("Segoe UI", 20, "bold"), text_color="#FFFFFF")
    etiqueta.pack(side="left", padx=16, pady=6)
    return banda, etiqueta


def ofrecer_impresion(ruta, padre=None) -> None:
    """Avisa dónde quedó un reporte y pregunta si se manda a la impresora."""
    opciones = {"parent": padre} if padre else {}
    if not messagebox.askyesno(
        "Reporte guardado",
        f"Guardado en:\n{ruta.resolve()}\n\n¿Enviar a la impresora?",
        **opciones,
    ):
        return
    try:
        imprimir_ticket_windows(ruta)
    except (OSError, AttributeError) as error:
        messagebox.showerror("Error al imprimir", str(error), **opciones)
