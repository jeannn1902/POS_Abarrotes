# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# FECHA: 10 de noviembre del 2026
# ARCHIVO: interfaz_pos.py
# ======================================================================

from tkinter import ttk

import customtkinter as ctk

from core.db import inicializar_bd
from core.respaldos import crear_respaldo
from ui.caja import CajaMixin
from ui.inventario import InventarioMixin
from ui.productos import ProductosMixin
from ui.tema import (
    COLOR_AZUL,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_FONDO,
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
    COLOR_VERDE,
    aplicar_tema,
)
from ui.ventas import VentasMixin

aplicar_tema()


class VentanaPOS(CajaMixin, InventarioMixin, ProductosMixin, VentasMixin, ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("POS_Abarrotes | Punto de Venta")
        self.geometry("1280x800")
        self.minsize(1050, 650)
        self.configure(fg_color=COLOR_FONDO)
        self.after(100, lambda: self.state("zoomed"))

        self.lineas_ticket = []
        self.modulo_actual = "ventas"
        self._sync_seleccion_ticket = False

        self.configurar_estilos_tabla()
        self.configurar_distribucion()
        self.crear_area_principal()
        self.crear_modulos()
        self.mostrar_modulo("ventas")
        self.configurar_atajos()
        self.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

    def configurar_estilos_tabla(self):
        estilo = ttk.Style(self)
        estilo.theme_use("default")
        estilo.configure(
            "Treeview",
            background=COLOR_PANEL,
            foreground=COLOR_TEXTO,
            fieldbackground=COLOR_PANEL,
            borderwidth=0,
            rowheight=54,
            font=("Segoe UI", 16),
        )
        estilo.configure(
            "Treeview.Heading",
            background="#E1EAF4",
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=(10, 12),
            font=("Segoe UI", 14, "bold"),
        )
        estilo.map(
            "Treeview",
            background=[("selected", "#2F6DB6")],
            foreground=[("selected", "#FFFFFF")],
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

        estilo.configure(
            "Ticket.Treeview",
            background=COLOR_PANEL,
            foreground=COLOR_TEXTO,
            fieldbackground=COLOR_PANEL,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=("Segoe UI", 15),
            indent=0,
        )
        estilo.map(
            "Ticket.Treeview",
            background=[("selected", COLOR_TICKET_SELECCION)],
            foreground=[("selected", "#FFFFFF")],
        )
        estilo.configure(
            "Ticket.Treeview.Heading",
            background=COLOR_TICKET_HEADER_BG,
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=(14, 13),
            font=("Segoe UI", 13, "bold"),
        )
        estilo.map("Ticket.Treeview.Heading", background=[("active", "#CBDCF0")])

        for nombre_estilo in (
            "Ticket.Treeview",
            "TicketAzul.Treeview",
            "TicketVerde.Treeview",
            "Buscar.Treeview",
        ):
            estilo.layout(nombre_estilo, [("Treeview.treearea", {"sticky": "nswe"})])

        estilo.configure(
            "TicketAzul.Treeview",
            background=COLOR_TICKET_FILA_AZUL_PAR,
            foreground=COLOR_TEXTO,
            fieldbackground=COLOR_TICKET_FILA_AZUL_PAR,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=("Segoe UI", 15),
            indent=0,
        )
        estilo.map(
            "TicketAzul.Treeview",
            background=[("selected", COLOR_TICKET_SELECCION)],
            foreground=[("selected", "#FFFFFF")],
        )
        estilo.configure(
            "TicketAzul.Treeview.Heading",
            background=COLOR_TICKET_HEADER_AZUL,
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=(14, 13),
            font=("Segoe UI", 13, "bold"),
        )
        estilo.map(
            "TicketAzul.Treeview.Heading",
            background=[("active", COLOR_TICKET_HEADER_AZUL_HOVER)],
        )

        estilo.configure(
            "TicketVerde.Treeview",
            background=COLOR_TICKET_FILA_VERDE_PAR,
            foreground=COLOR_TEXTO,
            fieldbackground=COLOR_TICKET_FILA_VERDE_PAR,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=("Segoe UI", 15),
            indent=0,
        )
        estilo.map(
            "TicketVerde.Treeview",
            background=[("selected", COLOR_TICKET_SELECCION)],
            foreground=[("selected", "#FFFFFF")],
        )
        estilo.configure(
            "TicketVerde.Treeview.Heading",
            background=COLOR_TICKET_HEADER_VERDE,
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=(14, 13),
            font=("Segoe UI", 13, "bold"),
        )
        estilo.map(
            "TicketVerde.Treeview.Heading",
            background=[("active", COLOR_TICKET_HEADER_VERDE_HOVER)],
        )

        estilo.configure(
            "Buscar.Treeview",
            background=COLOR_PANEL,
            foreground=COLOR_TEXTO,
            fieldbackground=COLOR_PANEL,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=("Segoe UI", 15),
            indent=0,
        )
        estilo.map(
            "Buscar.Treeview",
            background=[("selected", COLOR_TICKET_SELECCION)],
            foreground=[("selected", "#FFFFFF")],
        )
        estilo.configure(
            "Buscar.Treeview.Heading",
            background=COLOR_TICKET_HEADER_BG,
            foreground=COLOR_TEXTO,
            borderwidth=0,
            relief="flat",
            padding=(10, 10),
            font=("Segoe UI", 13, "bold"),
        )
        estilo.map("Buscar.Treeview.Heading", background=[("active", "#CBDCF0")])

    def configurar_distribucion(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def crear_area_principal(self):
        self.area_principal = ctk.CTkFrame(self, fg_color=COLOR_FONDO, corner_radius=0)
        self.area_principal.grid(row=0, column=0, sticky="nsew", padx=5, pady=4)
        self.area_principal.grid_columnconfigure(0, weight=1)
        self.area_principal.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(
            self.area_principal,
            fg_color=COLOR_PANEL,
            corner_radius=14,
            height=42,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.header.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self.frame_nav_top = ctk.CTkFrame(self.header, fg_color="transparent")
        self.frame_nav_top.pack(side="left", padx=12, pady=4)

        self.botones_nav = {}
        opciones = [
            ("ventas", "▦  [F1] Ventas"),
            ("productos", "▤  [F2] Productos"),
            ("inventario", "▥  [F3] Inventario"),
            ("corte", "▧  [F4] Corte"),
        ]
        for modulo, texto in opciones:
            boton = ctk.CTkButton(
                self.frame_nav_top,
                text=texto,
                height=34,
                width=140,
                corner_radius=10,
                font=("Segoe UI", 13, "bold"),
                fg_color="transparent",
                hover_color=COLOR_PANEL_SECUNDARIO,
                text_color=COLOR_TEXTO_SECUNDARIO,
                command=lambda m=modulo: self.mostrar_modulo(m),
            )
            boton.pack(side="left", padx=4)
            self.botones_nav[modulo] = boton

        self.lbl_estado = ctk.CTkLabel(
            self.header,
            text="● Sistema activo local",
            font=("Segoe UI", 13, "bold"),
            text_color=COLOR_VERDE,
        )
        self.lbl_estado.pack(side="right", padx=18)

        self.contenedor_modulos = ctk.CTkFrame(self.area_principal, fg_color="transparent")
        self.contenedor_modulos.grid(row=1, column=0, sticky="nsew")
        self.contenedor_modulos.grid_columnconfigure(0, weight=1)
        self.contenedor_modulos.grid_rowconfigure(0, weight=1)

    def crear_modulos(self):
        self.crear_modulo_ventas()
        self.crear_modulo_productos()
        self.crear_modulo_inventario()
        self.crear_modulo_corte()

    def _solo_en_ventas(self, accion):
        if self.modulo_actual == "ventas":
            accion()

    def configurar_atajos(self):
        self.bind("<F1>", lambda e: self.mostrar_modulo("ventas"))
        self.bind("<F2>", lambda e: self.mostrar_modulo("productos"))
        self.bind("<F3>", lambda e: self.mostrar_modulo("inventario"))
        self.bind("<F4>", lambda e: self.mostrar_modulo("corte"))
        self.bind("<F5>", lambda e: self._solo_en_ventas(self.cambiar_cantidad_seleccionada))
        self.bind(
            "<F7>",
            lambda e: self._solo_en_ventas(lambda: self.modal_movimiento_stock("entrada")),
        )
        self.bind(
            "<F8>",
            lambda e: self._solo_en_ventas(lambda: self.modal_movimiento_stock("salida")),
        )
        self.bind("<F10>", lambda e: self._solo_en_ventas(self.buscar_articulo_modal))
        self.bind("<F12>", lambda e: self._solo_en_ventas(self.cobrar_venta))
        self.bind("<Insert>", lambda e: self._solo_en_ventas(self.modal_articulo_varios))
        self.bind("<Delete>", self.borrar_articulo_seleccionado)

    def mostrar_modulo(self, nombre_modulo):
        self.modulo_actual = nombre_modulo
        modulos = {
            "ventas": self.frame_ventas,
            "productos": self.frame_productos_modulo,
            "inventario": self.frame_inventario_modulo,
            "corte": self.frame_corte_modulo,
        }
        for frame in modulos.values():
            frame.grid_forget()
        for modulo, boton in self.botones_nav.items():
            if modulo == nombre_modulo:
                boton.configure(
                    fg_color=COLOR_AZUL,
                    hover_color=COLOR_AZUL,
                    text_color="#FFFFFF",
                )
            else:
                boton.configure(
                    fg_color="transparent",
                    hover_color=COLOR_PANEL_SECUNDARIO,
                    text_color=COLOR_TEXTO_SECUNDARIO,
                )
        modulos[nombre_modulo].grid(row=0, column=0, sticky="nsew")
        if nombre_modulo == "ventas":
            self.entrada_codigo.focus_set()
        elif nombre_modulo == "productos":
            self.cargar_tabla_inventario()
        elif nombre_modulo == "inventario":
            self.cargar_pantalla_inventario()
        elif nombre_modulo == "corte":
            self.cargar_pantalla_corte()

    def _cerrar_aplicacion(self):
        crear_respaldo(motivo="cierre")
        self.destroy()


if __name__ == "__main__":
    inicializar_bd()
    app = VentanaPOS()
    app.mainloop()
