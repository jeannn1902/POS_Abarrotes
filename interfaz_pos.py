# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# FECHA: 10 de noviembre del 2026
# ARCHIVO: interfaz_pos.py
# ======================================================================

import customtkinter as ctk

from core.db import inicializar_bd
from core.respaldos import crear_respaldo
from ui.botones import Boton
from ui.busqueda import BusquedaMixin
from ui.caja import CajaMixin
from ui.estilos_tabla import configurar_estilos_tabla
from ui.inventario import InventarioMixin
from ui.productos import ProductosMixin
from ui.tema import (
    COLOR_AZUL,
    COLOR_BLANCO,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_FONDO,
    COLOR_PANEL,
    COLOR_TEXTO,
    COLOR_TICKET_HEADER_AZUL,
    COLOR_VERDE,
    aplicar_tema,
)
from ui.ventas import VentasMixin

aplicar_tema()


class VentanaPOS(BusquedaMixin, CajaMixin, InventarioMixin, ProductosMixin, VentasMixin, ctk.CTk):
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

        configurar_estilos_tabla(self)
        self.configurar_distribucion()
        self.crear_area_principal()
        self.crear_modulos()
        self.mostrar_modulo("ventas")
        self.configurar_atajos()
        self.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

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
            ("ventas", "[F1] Ventas"),
            ("productos", "[F2] Productos"),
            ("inventario", "[F3] Inventario"),
            ("corte", "[F4] Corte"),
        ]
        for modulo, texto in opciones:
            boton = Boton(
                self.frame_nav_top,
                texto,
                lambda m=modulo: self.mostrar_modulo(m),
                modulo,
                width=150,
                font=("Segoe UI", 13, "bold"),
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
            activo = modulo == nombre_modulo
            boton.configure(
                fg_color=COLOR_TICKET_HEADER_AZUL if activo else COLOR_BLANCO,
                border_color=COLOR_AZUL if activo else COLOR_BORDE,
                text_color=COLOR_AZUL if activo else COLOR_TEXTO,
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
