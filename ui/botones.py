"""Botones con borde e icono para toda la aplicación.

Los iconos se dibujan con Pillow, así no hacen falta archivos de imagen externos.
"""

from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

from ui.tema import COLOR_AZUL, COLOR_AZUL_HOVER, COLOR_TEXTO, COLOR_VERDE, COLOR_VERDE_HOVER

_AZUL = "#2563C9"
_VERDE = "#23855D"
_ROJO = "#C94A4A"
_NARANJA = "#D97706"
_GRIS = "#475569"
_BLANCO = "#FFFFFF"

# Figuras sobre una cuadrícula de 24 x 24.
# ("L", puntos) línea, ("R", caja) rectángulo, ("E", caja) círculo, ("P", puntos) relleno.
_ICONOS = {
    "ventas": (
        _AZUL,
        [
            ("L", [2, 4, 5, 4, 8, 16, 19, 16, 22, 7, 6, 7]),
            ("E", [8, 18, 11, 21]),
            ("E", [16, 18, 19, 21]),
        ],
    ),
    "productos": (
        _NARANJA,
        [("R", [3, 8, 21, 21]), ("L", [3, 8, 6, 3, 18, 3, 21, 8]), ("L", [12, 3, 12, 12])],
    ),
    "inventario": (
        _VERDE,
        [
            ("R", [4, 4, 20, 22]),
            ("R", [9, 2, 15, 6]),
            ("L", [8, 11, 16, 11]),
            ("L", [8, 16, 16, 16]),
        ],
    ),
    "corte": (_VERDE, [("R", [2, 6, 22, 18]), ("E", [9, 9, 15, 15])]),
    "nuevo": (_AZUL, [("L", [12, 3, 12, 21]), ("L", [3, 12, 21, 12])]),
    "editar": (_AZUL, [("L", [4, 20, 5, 15, 16, 4, 20, 8, 9, 19, 4, 20])]),
    "eliminar": (
        _ROJO,
        [
            ("L", [4, 6, 20, 6]),
            ("L", [9, 6, 9, 3, 15, 3, 15, 6]),
            ("L", [6, 6, 7, 21, 17, 21, 18, 6]),
            ("L", [12, 10, 12, 17]),
        ],
    ),
    "guardar": (_VERDE, [("L", [3, 13, 9, 19, 21, 5])]),
    "buscar": (_AZUL, [("E", [3, 3, 16, 16]), ("L", [15, 15, 21, 21])]),
    "cantidad": (
        _AZUL,
        [
            ("L", [8, 3, 6, 21]),
            ("L", [17, 3, 15, 21]),
            ("L", [3, 8, 21, 8]),
            ("L", [3, 16, 21, 16]),
        ],
    ),
    "entrada": (
        _VERDE,
        [("L", [12, 3, 12, 15]), ("L", [7, 10, 12, 15, 17, 10]), ("L", [4, 20, 20, 20])],
    ),
    "salida": (
        _NARANJA,
        [("L", [12, 15, 12, 3]), ("L", [7, 8, 12, 3, 17, 8]), ("L", [4, 20, 20, 20])],
    ),
    "imprimir": (_GRIS, [("R", [3, 9, 21, 17]), ("R", [7, 3, 17, 9]), ("R", [7, 14, 17, 21])]),
    "ticket": (
        _AZUL,
        [
            ("L", [5, 2, 19, 2, 19, 22, 16, 20, 12, 22, 8, 20, 5, 22, 5, 2]),
            ("L", [9, 8, 15, 8]),
            ("L", [9, 13, 15, 13]),
        ],
    ),
    "reporte": (
        _NARANJA,
        [
            ("L", [3, 3, 3, 21, 21, 21]),
            ("P", [6, 13, 9, 13, 9, 19, 6, 19]),
            ("P", [11, 8, 14, 8, 14, 19, 11, 19]),
            ("P", [16, 4, 19, 4, 19, 19, 16, 19]),
        ],
    ),
    "historial": (_GRIS, [("E", [3, 3, 21, 21]), ("L", [12, 7, 12, 12, 16, 14])]),
    "cancelar": (_ROJO, [("L", [5, 5, 19, 19]), ("L", [19, 5, 5, 19])]),
}

# tipo: (fondo, hover, borde, texto)
_TIPOS = {
    "normal": ("#FFFFFF", "#E3EDFB", "#4A6285", COLOR_TEXTO),
    "primario": (COLOR_AZUL, COLOR_AZUL_HOVER, "#183F80", _BLANCO),
    "exito": (COLOR_VERDE, COLOR_VERDE_HOVER, "#14513A", _BLANCO),
    "peligro": ("#C2414D", "#A5313C", "#7F242D", _BLANCO),
}


@lru_cache(maxsize=None)
def _icono(nombre: str, color: str) -> ctk.CTkImage:
    escala = 4
    imagen = Image.new("RGBA", (24 * escala, 24 * escala), (0, 0, 0, 0))
    lienzo = ImageDraw.Draw(imagen)
    for forma, puntos in _ICONOS[nombre][1]:
        p = [valor * escala for valor in puntos]
        if forma == "L":
            lienzo.line(p, fill=color, width=int(2.4 * escala), joint="curve")
        elif forma == "R":
            lienzo.rounded_rectangle(p, radius=2 * escala, outline=color, width=2 * escala)
        elif forma == "E":
            lienzo.ellipse(p, outline=color, width=2 * escala)
        else:
            lienzo.polygon(p, fill=color)
    return ctk.CTkImage(light_image=imagen, size=(18, 18))


class Boton(ctk.CTkButton):
    """Botón estándar del punto de venta: borde marcado, icono a la izquierda y texto."""

    def __init__(self, master, text, command, icono=None, tipo="normal", **opciones):
        fondo, hover, borde, texto = _TIPOS[tipo]
        ajustes = {
            "height": 38,
            "corner_radius": 6,
            "border_width": 2,
            "font": ("Segoe UI", 12, "bold"),
            "fg_color": fondo,
            "hover_color": hover,
            "border_color": borde,
            "text_color": texto,
        }
        ajustes.update(opciones)
        if icono:
            color = _ICONOS[icono][0] if tipo == "normal" else _BLANCO
            ajustes["image"] = _icono(icono, color)
            ajustes["compound"] = "left"
        super().__init__(master, text=text, command=command, **ajustes)

    def cambiar_tipo(self, tipo: str) -> None:
        fondo, hover, borde, texto = _TIPOS[tipo]
        self.configure(fg_color=fondo, hover_color=hover, border_color=borde, text_color=texto)
