"""Paleta de colores y configuración visual de POS_Abarrotes."""

import customtkinter as ctk

COLOR_FONDO = "#EAF0F7"
COLOR_SIDEBAR = "#20324A"
COLOR_PANEL = "#F9FBFE"
COLOR_PANEL_SECUNDARIO = "#E6EDF6"
COLOR_CAMPO = "#FFFFFF"
COLOR_BLANCO = "#FFFFFF"

COLOR_AZUL = "#2563C9"
COLOR_AZUL_HOVER = "#1E4FA3"
COLOR_AZUL_BORDE = "#183F80"
COLOR_CYAN = "#3285D1"

COLOR_VERDE = "#23855D"
COLOR_VERDE_HOVER = "#1B6849"
COLOR_VERDE_BORDE = "#14513A"

COLOR_ROJO = "#C94A4A"
COLOR_ROJO_HOVER = "#A5313C"
COLOR_ROJO_BORDE = "#7F242D"
COLOR_NARANJA = "#D97706"
COLOR_GRIS = "#475569"

COLOR_TEXTO = "#1E293B"
COLOR_TEXTO_SECUNDARIO = "#64748B"
COLOR_BORDE = "#B9C8D9"
COLOR_BORDE_SUAVE = "#D3DFEC"
COLOR_ACCION_SECUNDARIA = "#E7F0FF"
COLOR_ACCION_HOVER = "#D5E4FA"
COLOR_TARJETA_TOTAL = "#EAF8F0"
COLOR_TARJETA_EFECTIVO = "#EAF2FF"
COLOR_TARJETA_CAMBIO = "#FFF3E3"

# --- Escala tipográfica unificada ---
FUENTE_FAMILIA = "Segoe UI"
FUENTE_PEQUENA = (FUENTE_FAMILIA, 11)
FUENTE_NORMAL = (FUENTE_FAMILIA, 13)
FUENTE_BOTON = (FUENTE_FAMILIA, 12, "bold")
FUENTE_SUBTITULO = (FUENTE_FAMILIA, 15, "bold")
FUENTE_TITULO = (FUENTE_FAMILIA, 19, "bold")
FUENTE_TOTAL = (FUENTE_FAMILIA, 40, "bold")

# --- Acentos exclusivos de la tabla del ticket de ventas ---
COLOR_TICKET_HEADER_BG = "#DCE7F5"
COLOR_TICKET_HEADER_BORDE = "#A9C0DC"
COLOR_TICKET_FILA_PAR = "#FFFFFF"
COLOR_TICKET_FILA_IMPAR = "#EFF4FA"
COLOR_TICKET_SELECCION = "#2F6DB6"

# Acento AZUL de la columna Código y acento VERDE de la columna Importe.
# Cada una vive en su propia mini-tabla (ttk.Treeview) sincronizada con el resto,
# porque ttk.Treeview no permite pintar el fondo de una sola columna dentro de
# una misma tabla (el fondo solo se puede definir por FILA completa).
COLOR_TICKET_HEADER_AZUL = "#CFE0F7"
COLOR_TICKET_HEADER_AZUL_HOVER = "#BBD3F0"
COLOR_TICKET_FILA_AZUL_PAR = "#EAF2FF"
COLOR_TICKET_FILA_AZUL_IMPAR = "#D7E6FB"

COLOR_TICKET_HEADER_VERDE = "#CDEEDC"
COLOR_TICKET_HEADER_VERDE_HOVER = "#B9E4CE"
COLOR_TICKET_FILA_VERDE_PAR = "#EAF8F0"
COLOR_TICKET_FILA_VERDE_IMPAR = "#D7F0E2"


def aplicar_tema() -> None:
    """Aplica el modo claro y el tema azul global de CustomTkinter."""
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
