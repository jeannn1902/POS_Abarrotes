"""Módulo de interfaz para [F3] Inventario y ajustes manuales de stock."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from core.config import UMBRAL_STOCK_BAJO
from core.inventario import actualizar_stock
from core.productos import obtener_todos_los_productos
from ui.tema import (
    COLOR_AZUL,
    COLOR_AZUL_HOVER,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_FONDO,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_ROJO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_VERDE,
)


class InventarioMixin:
    """Agrupa la vista de inventario, KPIs y ajuste manual de stock."""

    def crear_modulo_inventario(self):
        self.frame_inventario_modulo = ctk.CTkFrame(
            self.contenedor_modulos, fg_color="transparent"
        )
        self.frame_inventario_modulo.grid_columnconfigure(0, weight=1)
        self.frame_inventario_modulo.grid_rowconfigure(1, weight=1)

        self.frame_kpis_inv = ctk.CTkFrame(self.frame_inventario_modulo, fg_color="transparent")
        self.frame_kpis_inv.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.frame_kpis_inv.grid_columnconfigure((0, 1, 2), weight=1)

        def crear_tarjeta_kpi(padre, col, titulo, color_valor):
            frame = ctk.CTkFrame(
                padre,
                fg_color=COLOR_PANEL,
                corner_radius=12,
                border_width=1,
                border_color=COLOR_BORDE_SUAVE,
            )
            frame.grid(row=0, column=col, sticky="ew", padx=6 if col == 1 else 0)
            ctk.CTkLabel(
                frame,
                text=titulo,
                font=("Segoe UI", 12, "bold"),
                text_color=COLOR_TEXTO_SECUNDARIO,
            ).pack(pady=(14, 2))
            lbl_val = ctk.CTkLabel(
                frame,
                text="0",
                font=("Segoe UI", 27, "bold"),
                text_color=color_valor,
            )
            lbl_val.pack(pady=(0, 14))
            return lbl_val

        self.lbl_kpi_total_prods = crear_tarjeta_kpi(
            self.frame_kpis_inv, 0, "TOTAL DE PRODUCTOS", COLOR_TEXTO
        )
        self.lbl_kpi_stock_ok = crear_tarjeta_kpi(
            self.frame_kpis_inv, 1, "STOCK SUFICIENTE", COLOR_VERDE
        )
        self.lbl_kpi_stock_bajo = crear_tarjeta_kpi(
            self.frame_kpis_inv,
            2,
            f"STOCK BAJO / AGOTADO (≤ {UMBRAL_STOCK_BAJO})",
            COLOR_ROJO,
        )

        self.frame_panel_inv = ctk.CTkFrame(
            self.frame_inventario_modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_panel_inv.grid(row=1, column=0, sticky="nsew")
        self.frame_panel_inv.grid_rowconfigure(1, weight=1)
        self.frame_panel_inv.grid_columnconfigure(0, weight=1)

        self.frame_top_inv_ctrl = ctk.CTkFrame(self.frame_panel_inv, fg_color="transparent")
        self.frame_top_inv_ctrl.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        self.frame_top_inv_ctrl.grid_columnconfigure(0, weight=1)

        self.ent_buscar_ctrl_inv = ctk.CTkEntry(
            self.frame_top_inv_ctrl,
            placeholder_text="Filtrar inventario por nombre o código...",
            font=("Segoe UI", 16),
            height=44,
            corner_radius=10,
            fg_color=COLOR_PANEL_SECUNDARIO,
            border_color=COLOR_BORDE,
        )
        self.ent_buscar_ctrl_inv.grid(row=0, column=0, sticky="ew", padx=(0, 15))

        self.btn_ajustar_stock = ctk.CTkButton(
            self.frame_top_inv_ctrl,
            text="+/- Entrada / Salida Manual",
            command=self.modal_ajustar_stock,
            height=40,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
        )
        self.btn_ajustar_stock.grid(row=0, column=1)

        self.frame_tree_ctrl = ctk.CTkFrame(self.frame_panel_inv, fg_color="transparent")
        self.frame_tree_ctrl.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 15))
        self.frame_tree_ctrl.grid_columnconfigure(0, weight=1)
        self.frame_tree_ctrl.grid_rowconfigure(0, weight=1)

        cols_ctrl = ("codigo", "nombre", "precio", "stock", "estado")
        self.tabla_ctrl_inv = ttk.Treeview(
            self.frame_tree_ctrl, columns=cols_ctrl, show="headings"
        )
        encabezados = [
            ("codigo", "CÓDIGO", 110, "w"),
            ("nombre", "PRODUCTO", 260, "w"),
            ("precio", "P. VENTA", 100, "e"),
            ("stock", "EXISTENCIAS", 100, "center"),
            ("estado", "ESTADO DE STOCK", 140, "center"),
        ]
        for col, texto, ancho, ancla in encabezados:
            self.tabla_ctrl_inv.heading(col, text=texto)
            self.tabla_ctrl_inv.column(col, width=ancho, anchor=ancla)

        scroll_ctrl = ttk.Scrollbar(
            self.frame_tree_ctrl, orient="vertical", command=self.tabla_ctrl_inv.yview
        )
        self.tabla_ctrl_inv.configure(yscrollcommand=scroll_ctrl.set)
        self.tabla_ctrl_inv.grid(row=0, column=0, sticky="nsew")
        scroll_ctrl.grid(row=0, column=1, sticky="ns")

        self.ent_buscar_ctrl_inv.bind(
            "<KeyRelease>",
            lambda e: self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip()),
        )

    def cargar_pantalla_inventario(self, filtro=""):
        for fila in self.tabla_ctrl_inv.get_children():
            self.tabla_ctrl_inv.delete(fila)

        productos = obtener_todos_los_productos()
        filtro = filtro.casefold()
        stock_ok = 0
        stock_critico = 0

        for p in productos:
            st = int(p["stock"])
            if st <= 0:
                estado = "⚠️ AGOTADO"
                stock_critico += 1
            elif st <= UMBRAL_STOCK_BAJO:
                estado = "⚡ STOCK BAJO"
                stock_critico += 1
            else:
                estado = "✓ NORMAL"
                stock_ok += 1

            nombre = str(p.get("nombre", ""))
            codigo = str(p.get("codigo", ""))

            if filtro in nombre.casefold() or filtro in codigo.casefold():
                self.tabla_ctrl_inv.insert(
                    "",
                    "end",
                    iid=str(p["codigo"]),
                    values=(
                        p["codigo"],
                        p["nombre"],
                        f"${float(p['precio_venta']):.2f}",
                        st,
                        estado,
                    ),
                )

        self.lbl_kpi_total_prods.configure(text=str(len(productos)))
        self.lbl_kpi_stock_ok.configure(text=str(stock_ok))
        self.lbl_kpi_stock_bajo.configure(text=str(stock_critico))

    def modal_ajustar_stock(self):
        seleccion = self.tabla_ctrl_inv.selection()
        if not seleccion:
            messagebox.showwarning("Selección requerida", "Selecciona un producto de la tabla.")
            return

        codigo = seleccion[0]
        valores = self.tabla_ctrl_inv.item(codigo)["values"]
        nombre, stock_actual = str(valores[1]), int(valores[3])

        ventana = ctk.CTkToplevel(self)
        ventana.title(f"Ajustar Stock - {nombre}")
        ventana.geometry("460x380")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Ajuste Manual de Inventario",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(padx=20, pady=(20, 4), anchor="w")
        frame_info = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        frame_info.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkLabel(
            frame_info,
            text=f"Stock Actual: {stock_actual} unidades",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_AZUL,
        ).pack(pady=10)

        seg_tipo = ctk.CTkSegmentedButton(
            ventana,
            values=["+ Entrada (Surtido)", "- Salida (Merma)"],
            font=("Segoe UI", 10),
        )
        seg_tipo.set("+ Entrada (Surtido)")
        seg_tipo.pack(fill="x", padx=20, pady=(0, 15))

        ent_cantidad = ctk.CTkEntry(
            ventana,
            placeholder_text="Cantidad. Ej. 10",
            font=("Segoe UI", 14),
            height=40,
            fg_color=COLOR_PANEL_SECUNDARIO,
            border_color=COLOR_BORDE,
        )
        ent_cantidad.pack(fill="x", padx=20, pady=(0, 20))
        ent_cantidad.focus_set()

        def procesar_ajuste():
            try:
                cant = int(ent_cantidad.get().strip())
                if cant <= 0:
                    return messagebox.showerror("Error", "Mayor a 0.", parent=ventana)
                es_entrada = "+" in seg_tipo.get()
                cantidad_ajuste = cant if es_entrada else -cant
                actualizar_stock(codigo, cantidad_ajuste)
                ventana.destroy()
                self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip())
                self.cargar_tabla_inventario()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Guardar Movimiento",
            command=procesar_ajuste,
            height=45,
            corner_radius=8,
            font=("Segoe UI", 10, "bold"),
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
        ).pack(fill="x", padx=20, pady=(0, 15))
        ventana.bind("<Return>", lambda e: procesar_ajuste())
