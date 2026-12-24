"""Estilos centralizados de ttk.Treeview y barras de desplazamiento."""

from tkinter import ttk

from ui.tema import (
    COLOR_BLANCO,
    COLOR_BORDE,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_TICKET_FILA_AZUL_PAR,
    COLOR_TICKET_FILA_VERDE_PAR,
    COLOR_TICKET_HEADER_AZUL,
    COLOR_TICKET_HEADER_AZUL_HOVER,
    COLOR_TICKET_HEADER_BG,
    COLOR_TICKET_HEADER_VERDE,
    COLOR_TICKET_HEADER_VERDE_HOVER,
    COLOR_TICKET_SELECCION,
    FUENTE_FAMILIA,
)


def configurar_estilos_tabla(root) -> ttk.Style:
    """Registra los estilos de tablas y scrollbars para toda la aplicación."""
    estilo = ttk.Style(root)
    estilo.theme_use("default")

    estilo.configure(
        "Treeview",
        background=COLOR_PANEL,
        foreground=COLOR_TEXTO,
        fieldbackground=COLOR_PANEL,
        borderwidth=0,
        rowheight=38,
        font=(FUENTE_FAMILIA, 15),
    )
    estilo.configure(
        "Treeview.Heading",
        background="#E1EAF4",
        foreground=COLOR_TEXTO,
        borderwidth=0,
        relief="flat",
        padding=(10, 10),
        font=(FUENTE_FAMILIA, 13, "bold"),
    )
    estilo.map(
        "Treeview",
        background=[("selected", COLOR_TICKET_SELECCION)],
        foreground=[("selected", COLOR_BLANCO)],
    )
    estilo.map("Treeview.Heading", background=[("active", "#D4E1EF")])

    estilo.configure(
        "Vertical.TScrollbar",
        background=COLOR_PANEL_SECUNDARIO,
        troughcolor=COLOR_PANEL,
        bordercolor=COLOR_PANEL,
        arrowcolor=COLOR_TEXTO_SECUNDARIO,
        relief="flat",
        borderwidth=0,
    )
    estilo.map("Vertical.TScrollbar", background=[("active", COLOR_BORDE)])

    for nombre_estilo in (
        "Ticket.Treeview",
        "TicketAzul.Treeview",
        "TicketVerde.Treeview",
        "Buscar.Treeview",
    ):
        estilo.layout(nombre_estilo, [("Treeview.treearea", {"sticky": "nswe"})])

    tablas_ticket = (
        ("Ticket.Treeview", COLOR_PANEL, COLOR_TICKET_HEADER_BG, "#CBDCF0", (14, 13)),
        (
            "TicketAzul.Treeview",
            COLOR_TICKET_FILA_AZUL_PAR,
            COLOR_TICKET_HEADER_AZUL,
            COLOR_TICKET_HEADER_AZUL_HOVER,
            (14, 13),
        ),
        (
            "TicketVerde.Treeview",
            COLOR_TICKET_FILA_VERDE_PAR,
            COLOR_TICKET_HEADER_VERDE,
            COLOR_TICKET_HEADER_VERDE_HOVER,
            (14, 13),
        ),
        ("Buscar.Treeview", COLOR_PANEL, COLOR_TICKET_HEADER_BG, "#CBDCF0", (10, 10)),
    )

    for nombre, fondo, header_bg, header_hover, padding in tablas_ticket:
        estilo.configure(
            nombre,
            background=fondo,
            foreground=COLOR_TEXTO,
            fieldbackground=fondo,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=(FUENTE_FAMILIA, 15),
            indent=0,
        )
        estilo.map(
            nombre,
            background=[("selected", COLOR_TICKET_SELECCION)],
            foreground=[("selected", COLOR_BLANCO)],
        )
        estilo.configure(
            f"{nombre}.Heading",
            background=header_bg,
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=padding,
            font=(FUENTE_FAMILIA, 13, "bold"),
        )
        estilo.map(f"{nombre}.Heading", background=[("active", header_hover)])

    return estilo
