"""Módulo de interfaz para [F2] Productos (alta, edición, búsqueda y eliminación)."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from core.productos import (
    actualizar_producto,
    agregar_producto,
    eliminar_producto,
    obtener_todos_los_productos,
)
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_ACCION_SECUNDARIA,
    COLOR_AZUL,
    COLOR_AZUL_HOVER,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
)


class ProductosMixin:
    """Agrupa la vista y operaciones CRUD del catálogo de productos."""

    def crear_modulo_productos(self):
        self.frame_productos_modulo = ctk.CTkFrame(
            self.contenedor_modulos, fg_color="transparent"
        )
        self.frame_productos_modulo.grid_columnconfigure(0, weight=3)
        self.frame_productos_modulo.grid_columnconfigure(1, weight=7)
        self.frame_productos_modulo.grid_rowconfigure(0, weight=1)

        self.frame_form_prod = ctk.CTkScrollableFrame(
            self.frame_productos_modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_form_prod.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ctk.CTkLabel(
            self.frame_form_prod,
            text="Datos del Producto",
            font=("Segoe UI", 17, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=10, pady=(15, 10))

        def crear_campo(padre, titulo, placeholder):
            ctk.CTkLabel(
                padre,
                text=titulo,
                font=("Segoe UI", 12, "bold"),
                text_color=COLOR_TEXTO_SECUNDARIO,
            ).pack(anchor="w", padx=10, pady=(8, 2))
            entrada = ctk.CTkEntry(
                padre,
                placeholder_text=placeholder,
                font=("Segoe UI", 16),
                height=44,
                corner_radius=10,
                fg_color=COLOR_PANEL_SECUNDARIO,
                border_color=COLOR_BORDE,
            )
            entrada.pack(fill="x", padx=10, pady=(0, 5))
            return entrada

        self.ent_prod_codigo = crear_campo(
            self.frame_form_prod, "CÓDIGO DE BARRAS", "Ej. 75010001"
        )
        self.ent_prod_nombre = crear_campo(
            self.frame_form_prod, "NOMBRE / DESCRIPCIÓN", "Ej. Sabritas Sal 45g"
        )
        self.ent_prod_pcompra = crear_campo(
            self.frame_form_prod, "PRECIO DE COMPRA ($)", "0.00"
        )
        self.ent_prod_pventa = crear_campo(
            self.frame_form_prod, "PRECIO DE VENTA ($)", "0.00"
        )
        self.ent_prod_stock = crear_campo(self.frame_form_prod, "STOCK INICIAL", "0")

        self.btn_guardar_prod = ctk.CTkButton(
            self.frame_form_prod,
            text="Guardar Producto",
            command=self.guardar_nuevo_producto,
            height=46,
            corner_radius=10,
            font=("Segoe UI", 17, "bold"),
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
        )
        self.btn_guardar_prod.pack(fill="x", padx=10, pady=(25, 10))
        self.btn_limpiar_prod = ctk.CTkButton(
            self.frame_form_prod,
            text="Limpiar Campos",
            command=self.limpiar_formulario_producto,
            height=36,
            corner_radius=10,
            font=("Segoe UI", 13),
            fg_color="transparent",
            border_width=1,
            text_color=COLOR_TEXTO_SECUNDARIO,
            hover_color=COLOR_PANEL_SECUNDARIO,
        )
        self.btn_limpiar_prod.pack(fill="x", padx=10, pady=(0, 15))

        self.frame_tabla_prod = ctk.CTkFrame(
            self.frame_productos_modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_tabla_prod.grid(row=0, column=1, sticky="nsew")
        self.frame_tabla_prod.grid_rowconfigure(1, weight=1)
        self.frame_tabla_prod.grid_columnconfigure(0, weight=1)

        self.frame_busqueda_prod = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_busqueda_prod.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        self.ent_buscar_inv = ctk.CTkEntry(
            self.frame_busqueda_prod,
            placeholder_text="Buscar producto por nombre o código...",
            font=("Segoe UI", 16),
            height=44,
            corner_radius=10,
            fg_color=COLOR_PANEL_SECUNDARIO,
            border_color=COLOR_BORDE,
        )
        self.ent_buscar_inv.pack(fill="x")
        self.ent_buscar_inv.bind(
            "<KeyRelease>",
            lambda e: self.cargar_tabla_inventario(self.ent_buscar_inv.get().strip()),
        )

        self.frame_tree_prod = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_tree_prod.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))
        self.frame_tree_prod.grid_columnconfigure(0, weight=1)
        self.frame_tree_prod.grid_rowconfigure(0, weight=1)

        self.tabla_inv = ttk.Treeview(
            self.frame_tree_prod,
            columns=("codigo", "nombre", "pcompra", "pventa", "stock"),
            show="headings",
        )
        encabezados = [
            ("codigo", "CÓDIGO", 110, 95, "w"),
            ("nombre", "NOMBRE DEL PRODUCTO", 250, 150, "w"),
            ("pcompra", "P. COMPRA", 115, 80, "e"),
            ("pventa", "P. VENTA", 115, 80, "e"),
            ("stock", "STOCK", 85, 60, "center"),
        ]
        for col, texto, ancho, minwidth, ancla in encabezados:
            self.tabla_inv.heading(col, text=texto)
            self.tabla_inv.column(col, width=ancho, minwidth=minwidth, anchor=ancla)

        scroll_inv = ttk.Scrollbar(
            self.frame_tree_prod, orient="vertical", command=self.tabla_inv.yview
        )
        self.tabla_inv.configure(yscrollcommand=scroll_inv.set)
        self.tabla_inv.grid(row=0, column=0, sticky="nsew")
        scroll_inv.grid(row=0, column=1, sticky="ns")

        self.frame_botones_inv = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_botones_inv.grid(row=2, column=0, sticky="e", padx=20, pady=(4, 20))
        self.btn_editar_prod = ctk.CTkButton(
            self.frame_botones_inv,
            text="Editar Seleccionado",
            command=self.cargar_producto_para_editar,
            height=38,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_ACCION_SECUNDARIA,
            hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            border_width=1,
            border_color=COLOR_BORDE,
        )
        self.btn_editar_prod.pack(side="left", padx=(0, 12))
        self.btn_eliminar_prod = ctk.CTkButton(
            self.frame_botones_inv,
            text="Eliminar Seleccionado",
            command=self.eliminar_producto_inventario,
            height=38,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color="#C2414D",
            hover_color="#A5313C",
        )
        self.btn_eliminar_prod.pack(side="left")
        self.cargar_tabla_inventario()

    def cargar_tabla_inventario(self, filtro=""):
        for fila in self.tabla_inv.get_children():
            self.tabla_inv.delete(fila)

        productos = obtener_todos_los_productos()
        filtro = filtro.casefold()

        for p in productos:
            nombre = str(p.get("nombre", "")).casefold()
            codigo = str(p.get("codigo", "")).casefold()
            if filtro in nombre or filtro in codigo:
                self.tabla_inv.insert(
                    "",
                    "end",
                    iid=str(p["codigo"]),
                    values=(
                        p["codigo"],
                        p["nombre"],
                        f"${float(p['precio_compra']):.2f}",
                        f"${float(p['precio_venta']):.2f}",
                        p["stock"],
                    ),
                )

    def limpiar_formulario_producto(self):
        self.ent_prod_codigo.configure(state="normal")
        self.ent_prod_codigo.delete(0, "end")
        self.ent_prod_nombre.delete(0, "end")
        self.ent_prod_pcompra.delete(0, "end")
        self.ent_prod_pventa.delete(0, "end")
        self.ent_prod_stock.delete(0, "end")
        self.ent_prod_codigo.focus_set()

    def guardar_nuevo_producto(self):
        codigo = self.ent_prod_codigo.get().strip()
        nombre = self.ent_prod_nombre.get().strip()
        pcompra = self.ent_prod_pcompra.get().strip()
        pventa = self.ent_prod_pventa.get().strip()
        stock = self.ent_prod_stock.get().strip()
        es_edicion = self.ent_prod_codigo.cget("state") == "disabled"
        try:
            if es_edicion:
                actualizar_producto(codigo, nombre, pcompra, pventa, stock)
                messagebox.showinfo("Éxito", f"'{nombre}' actualizado.")
            else:
                agregar_producto(codigo, nombre, pcompra, pventa, stock)
                messagebox.showinfo("Éxito", f"'{nombre}' agregado.")
            self.limpiar_formulario_producto()
            self.cargar_tabla_inventario()
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    def eliminar_producto_inventario(self):
        seleccion = self.tabla_inv.selection()
        if not seleccion:
            return

        codigo = seleccion[0]
        nombre = self.tabla_inv.item(codigo)["values"][1]

        if messagebox.askyesno("Confirmar", f"¿Eliminar '{nombre}'?"):
            try:
                eliminar_producto(codigo)
                self.cargar_tabla_inventario()
            except ValueError as e:
                messagebox.showerror("Error", str(e))

    def cargar_producto_para_editar(self):
        seleccion = self.tabla_inv.selection()
        if not seleccion:
            return

        codigo = seleccion[0]
        valores = self.tabla_inv.item(codigo)["values"]
        self.limpiar_formulario_producto()
        self.ent_prod_codigo.insert(0, codigo)
        self.ent_prod_nombre.insert(0, str(valores[1]))
        self.ent_prod_pcompra.insert(0, str(valores[2]).replace("$", "").strip())
        self.ent_prod_pventa.insert(0, str(valores[3]).replace("$", "").strip())
        self.ent_prod_stock.insert(0, str(valores[4]))
        self.ent_prod_codigo.configure(state="disabled")
