"""Módulo de interfaz para [F2] Productos (alta, edición, búsqueda y eliminación)."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from core.cantidades import formatear_cantidad
from core.config import UMBRAL_STOCK_BAJO
from core.departamentos import (
    agregar_departamento,
    eliminar_departamento,
    obtener_departamentos,
)
from core.dinero import parse_pesos
from core.productos import (
    actualizar_producto,
    agregar_producto,
    buscar_por_codigo,
    eliminar_producto,
    obtener_todos_los_productos,
)
from ui.botones import Boton
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_AZUL,
    COLOR_AZUL_HOVER,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_CAMPO,
    COLOR_FONDO,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_ROJO,
    COLOR_SIDEBAR,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_VERDE,
)

_SIN_DEPARTAMENTO = "Sin departamento"


class ProductosMixin:
    """Agrupa la vista y operaciones CRUD del catálogo de productos."""

    def crear_modulo_productos(self):
        self._mapa_departamentos_prod: dict[str, int | None] = {_SIN_DEPARTAMENTO: None}
        self._mapa_id_a_nombre_dep: dict[int, str] = {}

        self.frame_productos_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_productos_modulo.grid_columnconfigure(1, weight=1)
        self.frame_productos_modulo.grid_rowconfigure(2, weight=1)

        banda = ctk.CTkFrame(self.frame_productos_modulo, fg_color=COLOR_SIDEBAR, corner_radius=8)
        banda.grid(row=0, column=0, columnspan=2, sticky="ew")
        ctk.CTkLabel(
            banda, text="PRODUCTOS", font=("Segoe UI", 20, "bold"), text_color="#FFFFFF"
        ).pack(side="left", padx=16, pady=6)

        barra = ctk.CTkFrame(self.frame_productos_modulo, fg_color="transparent")
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        self.btn_limpiar_prod = Boton(
            barra, "Nuevo", self.limpiar_formulario_producto, "nuevo", width=130
        )
        self.btn_editar_prod = Boton(
            barra, "Modificar", self.cargar_producto_para_editar, "editar", width=130
        )
        self.btn_eliminar_prod = Boton(
            barra, "Eliminar", self.eliminar_producto_inventario, "eliminar", width=130
        )
        self.btn_departamentos = Boton(
            barra, "Departamentos", self.modal_departamentos, "historial", width=155
        )
        for boton in (
            self.btn_limpiar_prod,
            self.btn_editar_prod,
            self.btn_eliminar_prod,
            self.btn_departamentos,
        ):
            boton.pack(side="left", padx=(0, 8))

        self._crear_formulario_producto()
        self._crear_catalogo_productos()
        self.recargar_departamentos_ui()
        self.limpiar_formulario_producto()
        self.cargar_tabla_inventario()

    def _crear_formulario_producto(self):
        self.frame_form_prod = ctk.CTkScrollableFrame(
            self.frame_productos_modulo,
            width=410,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        form = self.frame_form_prod
        form.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        form.grid_columnconfigure(1, weight=1)

        self.lbl_titulo_form = ctk.CTkLabel(
            form, text="NUEVO PRODUCTO", font=("Segoe UI", 19, "bold"), text_color=COLOR_AZUL
        )
        self.lbl_titulo_form.grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 10))

        def campo(fila, etiqueta, ancho=None):
            ctk.CTkLabel(form, text=etiqueta, font=("Segoe UI", 13), text_color=COLOR_TEXTO).grid(
                row=fila, column=0, sticky="e", padx=(8, 8), pady=4
            )
            entrada = ctk.CTkEntry(
                form,
                font=("Segoe UI", 15),
                height=36,
                corner_radius=6,
                border_width=2,
                fg_color=COLOR_CAMPO,
                border_color=COLOR_BORDE,
            )
            if ancho:
                entrada.configure(width=ancho)
            entrada.grid(row=fila, column=1, sticky="w" if ancho else "ew", padx=(0, 8), pady=4)
            entrada.bind("<FocusIn>", lambda e: entrada.configure(border_color=COLOR_AZUL))
            entrada.bind("<FocusOut>", lambda e: entrada.configure(border_color=COLOR_BORDE))
            entrada.bind("<Return>", lambda e: self.guardar_nuevo_producto())
            return entrada

        def separador(fila, titulo):
            marco = ctk.CTkFrame(form, fg_color="transparent")
            marco.grid(row=fila, column=0, columnspan=2, sticky="ew", padx=8, pady=(12, 4))
            marco.grid_columnconfigure((0, 2), weight=1)
            for columna in (0, 2):
                ctk.CTkFrame(marco, height=3, width=20, fg_color=COLOR_AZUL).grid(
                    row=0, column=columna, sticky="ew"
                )
            ctk.CTkLabel(
                marco, text=titulo, font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXTO
            ).grid(row=0, column=1, padx=10)

        self.ent_prod_codigo = campo(1, "Código de barras")
        self.ent_prod_nombre = campo(2, "Descripción")
        self.ent_prod_pcompra = campo(3, "Precio costo ($)", 140)
        self.ent_prod_pventa = campo(4, "Precio venta ($)", 140)
        self.ent_prod_pmayoreo = campo(5, "Precio mayoreo ($)", 140)

        self.lbl_ganancia = ctk.CTkLabel(form, text="", font=("Segoe UI", 12, "bold"))
        self.lbl_ganancia.grid(row=6, column=1, sticky="w")
        for entrada in (self.ent_prod_pcompra, self.ent_prod_pventa):
            entrada.bind("<KeyRelease>", self._actualizar_ganancia)

        ctk.CTkLabel(form, text="Departamento", font=("Segoe UI", 13), text_color=COLOR_TEXTO).grid(
            row=7, column=0, sticky="e", padx=(8, 8), pady=4
        )
        self.var_prod_departamento = ctk.StringVar(value=_SIN_DEPARTAMENTO)
        self.opt_prod_departamento = ctk.CTkOptionMenu(
            form,
            variable=self.var_prod_departamento,
            values=[_SIN_DEPARTAMENTO],
            height=36,
            corner_radius=6,
            font=("Segoe UI", 13),
            fg_color=COLOR_CAMPO,
            button_color=COLOR_PANEL_SECUNDARIO,
            button_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            dropdown_fg_color=COLOR_CAMPO,
            dropdown_hover_color=COLOR_ACCION_HOVER,
            dropdown_text_color=COLOR_TEXTO,
        )
        self.opt_prod_departamento.grid(row=7, column=1, sticky="ew", padx=(0, 8), pady=4)

        separador(8, "Inventario")
        self.ent_prod_stock = campo(9, "Cantidad actual", 140)
        self.ent_prod_stock_min = campo(10, "Inv. mínimo", 140)

        self.var_prod_granel = ctk.BooleanVar(value=False)
        self.chk_prod_granel = ctk.CTkCheckBox(
            form,
            text="Se vende a granel (permite decimales)",
            variable=self.var_prod_granel,
            font=("Segoe UI", 13),
            text_color=COLOR_TEXTO,
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
            border_color=COLOR_BORDE,
        )
        self.chk_prod_granel.grid(row=11, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 4))

        self.btn_guardar_prod = Boton(
            form,
            "Guardar Producto",
            self.guardar_nuevo_producto,
            "guardar",
            "exito",
            height=44,
            font=("Segoe UI", 14, "bold"),
        )
        self.btn_guardar_prod.grid(row=12, column=0, columnspan=2, sticky="ew", padx=8, pady=16)

    def _crear_catalogo_productos(self):
        self.frame_tabla_prod = ctk.CTkFrame(
            self.frame_productos_modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        panel = self.frame_tabla_prod
        panel.grid(row=2, column=1, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        self.ent_buscar_inv = ctk.CTkEntry(
            panel,
            placeholder_text="Buscar producto por nombre o código...",
            font=("Segoe UI", 15),
            height=40,
            corner_radius=6,
            border_width=2,
            fg_color=COLOR_CAMPO,
            border_color=COLOR_BORDE,
        )
        self.ent_buscar_inv.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=12)
        self.ent_buscar_inv.bind("<KeyRelease>", lambda e: self.cargar_tabla_inventario())

        estilo = ttk.Style(self)
        estilo.configure("Catalogo.Treeview", rowheight=36, font=("Segoe UI", 13))
        estilo.configure("Catalogo.Treeview.Heading", font=("Segoe UI", 12, "bold"))

        columnas = [
            ("codigo", "CÓDIGO", 135, "w", False),
            ("nombre", "DESCRIPCIÓN", 150, "w", True),
            ("pcompra", "COSTO", 85, "e", False),
            ("pventa", "VENTA", 85, "e", False),
            ("pmayoreo", "MAYOREO", 85, "e", False),
            ("stock", "STOCK", 80, "center", False),
        ]
        self.tabla_inv = ttk.Treeview(
            panel,
            columns=[c[0] for c in columnas],
            show="headings",
            style="Catalogo.Treeview",
        )
        for col, texto, ancho, ancla, estira in columnas:
            self.tabla_inv.heading(col, text=texto, anchor=ancla)
            self.tabla_inv.column(col, width=ancho, minwidth=60, anchor=ancla, stretch=estira)
        self.tabla_inv.tag_configure("bajo", foreground=COLOR_ROJO)

        scroll = ttk.Scrollbar(panel, orient="vertical", command=self.tabla_inv.yview)
        self.tabla_inv.configure(yscrollcommand=scroll.set)
        self.tabla_inv.grid(row=1, column=0, sticky="nsew", padx=(14, 0), pady=(0, 14))
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 14), pady=(0, 14))
        self.tabla_inv.bind("<Double-1>", self._doble_clic_producto)

    def recargar_departamentos_ui(self):
        deps = obtener_departamentos()
        self._mapa_departamentos_prod = {_SIN_DEPARTAMENTO: None}
        self._mapa_id_a_nombre_dep = {}
        for d in deps:
            self._mapa_departamentos_prod[d["nombre"]] = d["id"]
            self._mapa_id_a_nombre_dep[d["id"]] = d["nombre"]

        opciones = list(self._mapa_departamentos_prod.keys())
        actual = self.var_prod_departamento.get()
        self.opt_prod_departamento.configure(values=opciones)
        if actual not in self._mapa_departamentos_prod:
            self.var_prod_departamento.set(_SIN_DEPARTAMENTO)

        if hasattr(self, "var_filtro_dep_inv"):
            self.recargar_filtro_departamentos_inv()

    def modal_departamentos(self):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Departamentos")
        ventana.geometry("420x420")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Gestión de Departamentos",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=18, pady=(16, 10))

        frame_nuevo = ctk.CTkFrame(ventana, fg_color="transparent")
        frame_nuevo.pack(fill="x", padx=18, pady=(0, 10))
        ent_nombre = ctk.CTkEntry(
            frame_nuevo,
            placeholder_text="Nombre del departamento...",
            font=("Segoe UI", 14),
            height=36,
        )
        ent_nombre.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tabla = ttk.Treeview(ventana, columns=("nombre",), show="headings", height=9)
        tabla.heading("nombre", text="DEPARTAMENTO", anchor="w")
        tabla.column("nombre", anchor="w", stretch=True)
        tabla.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        def refrescar():
            tabla.delete(*tabla.get_children())
            for d in obtener_departamentos():
                tabla.insert("", "end", iid=str(d["id"]), values=(d["nombre"],))
            self.recargar_departamentos_ui()

        def crear(event=None):
            nombre = ent_nombre.get().strip()
            if not nombre:
                return
            try:
                agregar_departamento(nombre)
                ent_nombre.delete(0, "end")
                refrescar()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        def eliminar():
            sel = tabla.selection()
            if not sel:
                return
            dep_id = int(sel[0])
            nombre = tabla.item(sel[0])["values"][0]
            if messagebox.askyesno("Confirmar", f"¿Eliminar '{nombre}'?", parent=ventana):
                try:
                    eliminar_departamento(dep_id)
                    refrescar()
                except ValueError as e:
                    messagebox.showerror("Error", str(e), parent=ventana)

        Boton(frame_nuevo, "Agregar", crear, "nuevo", "exito", height=36, width=100).pack(
            side="right"
        )
        Boton(ventana, "Eliminar seleccionado", eliminar, "eliminar", "peligro", height=38).pack(
            fill="x", padx=18, pady=(0, 16)
        )
        ent_nombre.bind("<Return>", crear)
        ventana.bind("<Escape>", lambda e: ventana.destroy())
        refrescar()
        ent_nombre.focus_set()

    def _doble_clic_producto(self, event):
        if self.tabla_inv.identify_row(event.y):
            self.cargar_producto_para_editar()

    def _actualizar_ganancia(self, event=None):
        try:
            compra = parse_pesos(self.ent_prod_pcompra.get())
            venta = parse_pesos(self.ent_prod_pventa.get())
            ganancia = venta - compra
            margen = ganancia / venta * 100
        except (ValueError, ArithmeticError):
            self.lbl_ganancia.configure(text="")
            return
        self.lbl_ganancia.configure(
            text=f"Ganancia: ${ganancia:,.2f} por pieza ({margen:.1f}%)",
            text_color=COLOR_VERDE if ganancia > 0 else COLOR_ROJO,
        )

    def cargar_tabla_inventario(self, filtro=None):
        if filtro is None:
            filtro = self.ent_buscar_inv.get().strip()
        filtro = filtro.casefold()
        self.tabla_inv.delete(*self.tabla_inv.get_children())

        for p in obtener_todos_los_productos():
            if filtro in p["nombre"].casefold() or filtro in p["codigo"].casefold():
                mayoreo_txt = f"${p['precio_mayoreo']:,.2f}" if p["precio_mayoreo"] > 0 else "—"
                self.tabla_inv.insert(
                    "",
                    "end",
                    iid=p["codigo"],
                    values=(
                        p["codigo"],
                        p["nombre"],
                        f"${p['precio_compra']:,.2f}",
                        f"${p['precio_venta']:,.2f}",
                        mayoreo_txt,
                        formatear_cantidad(p["stock"]),
                    ),
                    tags=("bajo",) if p["stock"] <= p["stock_minimo"] else (),
                )

    def limpiar_formulario_producto(self):
        self.lbl_titulo_form.configure(text="NUEVO PRODUCTO")
        self.lbl_ganancia.configure(text="")
        self.ent_prod_codigo.configure(state="normal", text_color=COLOR_TEXTO)
        self.var_prod_granel.set(False)
        self.var_prod_departamento.set(_SIN_DEPARTAMENTO)
        for entrada in (
            self.ent_prod_codigo,
            self.ent_prod_nombre,
            self.ent_prod_pcompra,
            self.ent_prod_pventa,
            self.ent_prod_pmayoreo,
            self.ent_prod_stock,
            self.ent_prod_stock_min,
        ):
            entrada.delete(0, "end")
        self.ent_prod_pmayoreo.insert(0, "0.00")
        self.ent_prod_stock_min.insert(0, str(UMBRAL_STOCK_BAJO))
        self.ent_prod_codigo.focus_set()

    def guardar_nuevo_producto(self):
        codigo = self.ent_prod_codigo.get().strip()
        nombre = self.ent_prod_nombre.get().strip()
        pcompra = self.ent_prod_pcompra.get().strip()
        pventa = self.ent_prod_pventa.get().strip()
        pmayoreo = self.ent_prod_pmayoreo.get().strip() or "0"
        stock = self.ent_prod_stock.get().strip()
        stock_min = self.ent_prod_stock_min.get().strip() or str(UMBRAL_STOCK_BAJO)
        departamento_id = self._mapa_departamentos_prod.get(self.var_prod_departamento.get())
        a_granel = self.var_prod_granel.get()
        es_edicion = self.ent_prod_codigo.cget("state") == "disabled"
        try:
            if es_edicion:
                actualizar_producto(
                    codigo,
                    nombre,
                    pcompra,
                    pventa,
                    stock,
                    a_granel=a_granel,
                    precio_mayoreo=pmayoreo,
                    stock_minimo=stock_min,
                    departamento_id=departamento_id,
                )
                mensaje = f"'{nombre}' actualizado."
            else:
                agregar_producto(
                    codigo,
                    nombre,
                    pcompra,
                    pventa,
                    stock,
                    a_granel=a_granel,
                    precio_mayoreo=pmayoreo,
                    stock_minimo=stock_min,
                    departamento_id=departamento_id,
                )
                mensaje = f"'{nombre}' agregado."
        except (ValueError, ArithmeticError) as e:
            messagebox.showerror("Error", str(e) or "Revisa los importes.")
            return
        messagebox.showinfo("Éxito", mensaje)
        self.limpiar_formulario_producto()
        self.cargar_tabla_inventario()

    def _producto_seleccionado(self):
        seleccion = self.tabla_inv.selection()
        if not seleccion:
            messagebox.showwarning("Selección requerida", "Selecciona un producto de la tabla.")
            return None
        producto = buscar_por_codigo(seleccion[0])
        if producto is None:
            messagebox.showerror("No encontrado", "El producto ya no existe.")
        return producto

    def eliminar_producto_inventario(self):
        producto = self._producto_seleccionado()
        if producto is None:
            return
        if messagebox.askyesno("Confirmar", f"¿Eliminar '{producto['nombre']}'?"):
            try:
                eliminar_producto(producto["codigo"])
            except ValueError as e:
                messagebox.showerror("Error", str(e))
                return
            self.limpiar_formulario_producto()
            self.cargar_tabla_inventario()

    def editar_producto(self, codigo):
        """Abre F2 con el producto indicado listo para modificar."""
        self.mostrar_modulo("productos")
        self.ent_buscar_inv.delete(0, "end")
        self.cargar_tabla_inventario()
        if self.tabla_inv.exists(codigo):
            self.tabla_inv.selection_set(codigo)
            self.tabla_inv.see(codigo)
            self.cargar_producto_para_editar()

    def cargar_producto_para_editar(self):
        producto = self._producto_seleccionado()
        if producto is None:
            return
        self.recargar_departamentos_ui()
        self.limpiar_formulario_producto()
        self.lbl_titulo_form.configure(text="MODIFICAR PRODUCTO")
        self.ent_prod_codigo.insert(0, producto["codigo"])
        self.ent_prod_nombre.insert(0, producto["nombre"])
        self.ent_prod_pcompra.insert(0, f"{producto['precio_compra']:.2f}")
        self.ent_prod_pventa.insert(0, f"{producto['precio_venta']:.2f}")
        self.ent_prod_pmayoreo.delete(0, "end")
        self.ent_prod_pmayoreo.insert(0, f"{producto['precio_mayoreo']:.2f}")
        self.ent_prod_stock.insert(0, formatear_cantidad(producto["stock"]))
        self.ent_prod_stock_min.delete(0, "end")
        self.ent_prod_stock_min.insert(0, formatear_cantidad(producto["stock_minimo"]))
        dep_id = producto.get("departamento_id")
        self.var_prod_departamento.set(
            self._mapa_id_a_nombre_dep.get(dep_id, _SIN_DEPARTAMENTO)
        )
        self.var_prod_granel.set(bool(producto.get("a_granel", False)))
        self.ent_prod_codigo.configure(state="disabled", text_color=COLOR_TEXTO_SECUNDARIO)
        self._actualizar_ganancia()
        self.ent_prod_nombre.focus_set()
