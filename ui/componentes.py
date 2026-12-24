"""Piezas visuales compartidas entre pantallas."""

from tkinter import messagebox

import customtkinter as ctk

from core.tickets import imprimir_ticket_windows
from ui.tema import COLOR_SIDEBAR


def centrar_modal(
    ventana,
    master,
    ancho_logico: int | None = None,
    alto_logico: int | None = None,
    ajuste_y: int = 0,
    margen_ancho: int = 40,
    margen_alto: int = 40,
    min_ancho_px: int = 720,
    min_alto_px: int = 440,
    al_enfocar=None,
    retraso_ms: int = 100,
):
    """Centra un CTkToplevel sobre master respetando el escalado de Windows y lo muestra."""
    ventana.update_idletasks()
    escala = ctk.ScalingTracker.get_window_scaling(ventana)

    if ancho_logico is None or alto_logico is None:
        ancho_px = ventana.winfo_reqwidth()
        alto_px = ventana.winfo_reqheight()
    else:
        max_ancho_px = max(min_ancho_px, master.winfo_width() - margen_ancho)
        max_alto_px = max(min_alto_px, master.winfo_height() - margen_alto)
        ancho_px = min(round(ancho_logico * escala), max_ancho_px)
        alto_px = min(round(alto_logico * escala), max_alto_px)

    x = master.winfo_rootx() + max(0, (master.winfo_width() - ancho_px) // 2)
    y = master.winfo_rooty() + max(
        8, (master.winfo_height() - alto_px) // 2 + round(ajuste_y * escala)
    )

    ventana.geometry(f"{round(ancho_px / escala)}x{round(alto_px / escala)}+{x}+{y}")
    ventana.deiconify()

    def _enfocar():
        if ventana.winfo_exists():
            ventana.lift()
            ventana.grab_set()
            if al_enfocar is not None:
                al_enfocar()

    ventana.after(retraso_ms, _enfocar)


def crear_banda(
    padre,
    titulo: str,
    *,
    alto: int | None = None,
    color: str | None = None,
    tamano_fuente: int = 20,
):
    """Franja de título de cada módulo. Devuelve (marco, etiqueta)."""
    banda = ctk.CTkFrame(
        padre,
        fg_color=color or COLOR_SIDEBAR,
        corner_radius=8,
        **({"height": alto} if alto is not None else {}),
    )
    etiqueta = ctk.CTkLabel(
        banda,
        text=titulo,
        font=("Segoe UI", tamano_fuente, "bold"),
        text_color="#FFFFFF",
        fg_color="transparent",
    )
    if alto is None:
        etiqueta.pack(side="left", padx=16, pady=6)
    else:
        # La altura fija evita que el fondo se reduzca al tamaño de la etiqueta.
        banda.grid_propagate(False)
        banda.grid_columnconfigure(0, weight=1)
        etiqueta.grid(row=0, column=0, sticky="w", padx=16)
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
