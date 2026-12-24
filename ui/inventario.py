"""Módulo de interfaz para [F3] Inventario: reporte, existencias bajas y movimientos."""

from datetime import date
from decimal import Decimal
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from core.cantidades import formatear_cantidad, parse_cantidad
from core.config import UMBRAL_STOCK_BAJO
from core.departamentos import obtener_departamentos
from core.exportar import exportar_inventario_csv, formatear_inventario, guardar_reporte
from core.inventario import actualizar_stock, listar_movimientos
from core.productos import buscar_por_codigo, obtener_todos_los_productos
from ui.botones import Boton
from ui.componentes import crear_banda, ofrecer_impresion
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_AZUL,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_CAMPO,
    COLOR_FONDO,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_ROJO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_TICKET_HEADER_AZUL,
    COLOR_VERDE,
)

_TODOS_DEPARTAMENTOS = "Todos los departamentos"
_TITULOS = {
    "reporte": "REPORTE DE INVENTARIO",
    "bajos": "PRODUCTOS BAJOS EN INVENTARIO",
    "movimientos": "REPORTE DE MOVIMIENTOS",
}
_COLUMNAS_PRODUCTOS = [
    ("codigo", "CÓDIGO", 170, "w", False),
    ("nombre", "DESCRIPCIÓN DEL PRODUCTO", 220, "w", True),
    ("costo", "COSTO", 110, "e", False),
    ("venta", "PRECIO VENTA", 175, "e", False),
    ("stock", "EXISTENCIA", 130, "center", False),
    ("minimo", "INV. MÍNIMO", 140, "center", False),
]
_COLUMNAS_MOVIMIENTOS = [
    ("fecha", "FECHA", 235, "w", False),
    ("nombre", "PRODUCTO", 200, "w", True),
    ("tipo", "TIPO", 120, "w", False),
    ("cantidad", "CANT.", 80, "center", False),
    ("quedan", "QUEDAN", 100, "center", False),
    ("motivo", "MOTIVO", 200, "w", True),
]


class InventarioMixin:
    """Agrupa la vista de inventario, sus reportes y el ajuste manual de stock."""

    def crear_modulo_inventario(self):
        self._mapa_filtro_dep_inv: dict[str, int | None] = {_TODOS_DEPARTAMENTOS: None}

        self.frame_inventario_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        modulo = self.frame_inventario_modulo
        modulo.grid_columnconfigure(0, weight=1)
        modulo.grid_rowconfigure(2, weight=1)
        self.vista_inventario = "reporte"

        banda, _ = crear_banda(modulo, "INVENTARIO")
        banda.grid(row=0, column=0, sticky="ew")

        barra = ctk.CTkFrame(modulo, fg_color="transparent")
        barra.grid(row=1, column=0, sticky="ew", pady=8)
        opciones = [
            ("Agregar a Inv.", lambda: self.modal_ajustar_stock("entrada"), "entrada"),
            ("Ajustes", lambda: self.modal_ajustar_stock("salida"), "editar"),
            ("Productos bajos", lambda: self.cambiar_vista_inventario("bajos"), "salida"),
            ("Reporte de Inventario", lambda: self.cambiar_vista_inventario("reporte"), "reporte"),
            (
                "Reporte de Movimientos",
                lambda: self.cambiar_vista_inventario("movimientos"),
                "historial",
            ),
        ]
        for texto, comando, icono in opciones:
            Boton(barra, texto, comando, icono, font=("Segoe UI", 13, "bold")).pack(
                side="left", padx=(0, 8)
            )

        panel = ctk.CTkFrame(
            modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        panel.grid(row=2, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(3, weight=1)

        self.lbl_titulo_inv = ctk.CTkLabel(
            panel, text="", font=("Segoe UI", 20, "bold"), text_color=COLOR_AZUL
        )
        self.lbl_titulo_inv.grid(row=0, column=0, sticky="w", padx=18, pady=(10, 0))

        totales = ctk.CTkFrame(panel, fg_color="transparent")
        totales.grid(row=1, column=0, sticky="w", padx=18, pady=(2, 6))

        def total(columna, titulo, color):
            ctk.CTkLabel(
                totales,
                text=titulo,
                font=("Segoe UI", 13, "bold"),
                text_color=COLOR_TEXTO_SECUNDARIO,
            ).grid(row=0, column=columna, padx=(0, 60))
            valor = ctk.CTkLabel(totales, text="0", font=("Segoe UI", 28, "bold"), text_color=color)
            valor.grid(row=1, column=columna, padx=(0, 60))
            return valor

        self.lbl_costo_inventario = total(0, "Costo del inventario", COLOR_VERDE)
        self.lbl_piezas_inventario = total(1, "Piezas en inventario", COLOR_TEXTO)
        self.lbl_bajos_inventario = total(2, "Productos bajos", COLOR_ROJO)

        acciones = ctk.CTkFrame(panel, fg_color="transparent")
        acciones.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.ent_buscar_ctrl_inv = ctk.CTkEntry(
            acciones,
            placeholder_text="Buscar por nombre o código...",
            font=("Segoe UI", 15),
            height=40,
            corner_radius=6,
            border_width=2,
            fg_color=COLOR_CAMPO,
            border_color=COLOR_BORDE,
        )
        self.ent_buscar_ctrl_inv.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.ent_buscar_ctrl_inv.bind(
            "<KeyRelease>",
            lambda e: self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip()),
        )

        self.var_filtro_dep_inv = ctk.StringVar(value=_TODOS_DEPARTAMENTOS)
        self.opt_filtro_dep_inv = ctk.CTkOptionMenu(
            acciones,
            variable=self.var_filtro_dep_inv,
            values=[_TODOS_DEPARTAMENTOS],
            height=40,
            width=190,
            corner_radius=6,
            font=("Segoe UI", 13),
            fg_color=COLOR_CAMPO,
            button_color=COLOR_PANEL_SECUNDARIO,
            button_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            dropdown_fg_color=COLOR_CAMPO,
            dropdown_hover_color=COLOR_ACCION_HOVER,
            dropdown_text_color=COLOR_TEXTO,
            command=lambda _v: self.cargar_pantalla_inventario(),
        )
        self.opt_filtro_dep_inv.pack(side="left", padx=(0, 8))

        for texto, comando, icono in (
            ("Modificar Producto", self.modificar_producto_inventario, "editar"),
            ("Exportar", self.exportar_inventario, "guardar"),
            ("Imprimir", self.imprimir_inventario, "imprimir"),
        ):
            Boton(acciones, texto, comando, icono, height=40, width=100).pack(
                side="left", padx=(0, 8)
            )

        marco = ctk.CTkFrame(panel, fg_color="transparent")
        marco.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 12))
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        self.tabla_ctrl_inv = ttk.Treeview(marco, show="headings")
        self.tabla_ctrl_inv.tag_configure("bajo", foreground=COLOR_ROJO)
        scroll = ttk.Scrollbar(marco, orient="vertical", command=self.tabla_ctrl_inv.yview)
        self.tabla_ctrl_inv.configure(yscrollcommand=scroll.set)
        self.tabla_ctrl_inv.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.recargar_filtro_departamentos_inv()
        self._configurar_columnas_inventario()

    def recargar_filtro_departamentos_inv(self):
        self._mapa_filtro_dep_inv = {_TODOS_DEPARTAMENTOS: None}
        for d in obtener_departamentos():
            self._mapa_filtro_dep_inv[d["nombre"]] = d["id"]
        actual = self.var_filtro_dep_inv.get()
        self.opt_filtro_dep_inv.configure(values=list(self._mapa_filtro_dep_inv.keys()))
        if actual not in self._mapa_filtro_dep_inv:
            self.var_filtro_dep_inv.set(_TODOS_DEPARTAMENTOS)

    def _configurar_columnas_inventario(self):
        movimientos = self.vista_inventario == "movimientos"
        columnas = _COLUMNAS_MOVIMIENTOS if movimientos else _COLUMNAS_PRODUCTOS
        self.tabla_ctrl_inv.configure(columns=[c[0] for c in columnas])
        for col, texto, ancho, ancla, estira in columnas:
            self.tabla_ctrl_inv.heading(col, text=texto, anchor=ancla)
            self.tabla_ctrl_inv.column(col, width=ancho, minwidth=70, anchor=ancla, stretch=estira)
        self.lbl_titulo_inv.configure(text=_TITULOS[self.vista_inventario])

    def cambiar_vista_inventario(self, vista):
        self.vista_inventario = vista
        self.tabla_ctrl_inv.delete(*self.tabla_ctrl_inv.get_children())
        self._configurar_columnas_inventario()
        self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip())

    def _productos_visibles(self, productos=None):
        productos = productos if productos is not None else obtener_todos_los_productos()
        filtro = self.ent_buscar_ctrl_inv.get().strip().casefold()
        dep_id = self._mapa_filtro_dep_inv.get(self.var_filtro_dep_inv.get())
        return [
            p
            for p in productos
            if (filtro in p["nombre"].casefold() or filtro in p["codigo"].casefold())
            and (dep_id is None or p.get("departamento_id") == dep_id)
            and (self.vista_inventario != "bajos" or p["stock"] <= p["stock_minimo"])
        ]

    def cargar_pantalla_inventario(self, filtro=""):
        # El filtro se lee del buscador; el parámetro se conserva por compatibilidad.
        self.tabla_ctrl_inv.delete(*self.tabla_ctrl_inv.get_children())
        productos = obtener_todos_los_productos()

        costo = sum((p["precio_compra"] * p["stock"] for p in productos), Decimal("0.00"))
        self.lbl_costo_inventario.configure(text=f"${costo:,.2f}")
        total_unidades = sum((p["stock"] for p in productos), Decimal("0.000"))
        self.lbl_piezas_inventario.configure(text=formatear_cantidad(total_unidades))
        bajos = sum(1 for p in productos if p["stock"] <= p["stock_minimo"])
        self.lbl_bajos_inventario.configure(text=str(bajos))

        if self.vista_inventario == "movimientos":
            self._cargar_movimientos()
            return

        for p in self._productos_visibles(productos):
            self.tabla_ctrl_inv.insert(
                "",
                "end",
                iid=p["codigo"],
                values=(
                    p["codigo"],
                    p["nombre"],
                    f"${p['precio_compra']:,.2f}",
                    f"${p['precio_venta']:,.2f}",
                    formatear_cantidad(p["stock"]),
                    formatear_cantidad(p["stock_minimo"]),
                ),
                tags=("bajo",) if p["stock"] <= p["stock_minimo"] else (),
            )

    def _cargar_movimientos(self):
        nombres = {
            p["codigo"]: p["nombre"] for p in obtener_todos_los_productos(incluir_inactivos=True)
        }
        filtro = self.ent_buscar_ctrl_inv.get().strip().casefold()
        for m in listar_movimientos(limite=300):
            nombre = nombres.get(m["codigo"], m["codigo"])
            if filtro in nombre.casefold() or filtro in m["codigo"].casefold():
                signo = "+" if m["cantidad"] >= 0 else "-"
                cant_txt = f"{signo}{formatear_cantidad(abs(m['cantidad']))}"
                self.tabla_ctrl_inv.insert(
                    "",
                    "end",
                    values=(
                        m["fecha"],
                        nombre,
                        m["tipo"].capitalize(),
                        cant_txt,
                        formatear_cantidad(m["stock_resultante"]),
                        m["motivo"],
                    ),
                )

    def _codigo_inventario_seleccionado(self):
        seleccion = self.tabla_ctrl_inv.selection()
        if self.vista_inventario == "movimientos" or not seleccion:
            messagebox.showwarning(
                "Selección requerida",
                "Selecciona un producto en el Reporte de Inventario o en Productos bajos.",
            )
            return None
        return seleccion[0]

    def modificar_producto_inventario(self):
        codigo = self._codigo_inventario_seleccionado()
        if codigo is not None:
            self.editar_producto(codigo)

    def exportar_inventario(self):
        ruta = filedialog.asksaveasfilename(
            title="Exportar inventario",
            defaultextension=".csv",
            initialfile=f"inventario_{date.today():%Y-%m-%d}.csv",
            filetypes=[("Excel (CSV)", "*.csv")],
        )
        if not ruta:
            return
        try:
            exportar_inventario_csv(self._productos_visibles(), ruta, UMBRAL_STOCK_BAJO)
        except OSError as error:
            messagebox.showerror("Error al exportar", str(error))
            return
        messagebox.showinfo("Exportado", f"Inventario guardado en:\n{ruta}")

    def imprimir_inventario(self):
        try:
            texto = formatear_inventario(self._productos_visibles())
            ruta = guardar_reporte(texto, "inventario")
        except OSError as error:
            messagebox.showerror("Error al guardar", str(error))
            return
        ofrecer_impresion(ruta)

    def modal_ajustar_stock(self, tipo="entrada"):
        codigo = self._codigo_inventario_seleccionado()
        if codigo is None:
            return
        producto = buscar_por_codigo(codigo)
        if producto is None:
            messagebox.showerror("No encontrado", "El producto ya no existe.")
            return

        es_granel = bool(producto.get("a_granel", False))
        unidad_txt = "(a granel)" if es_granel else "piezas"

        ventana = ctk.CTkToplevel(self)
        ventana.title(f"Ajustar Stock - {producto['nombre']}")
        ventana.geometry("460x320")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana, text=producto["nombre"], font=("Segoe UI", 18, "bold"), text_color=COLOR_TEXTO
        ).pack(padx=20, pady=(18, 2), anchor="w")
        ctk.CTkLabel(
            ventana,
            text=f"Existencia actual: {formatear_cantidad(producto['stock'])} {unidad_txt}",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_AZUL,
        ).pack(padx=20, pady=(0, 12), anchor="w")

        entrada, salida = "+ Entrada (Surtido)", "- Salida (Merma)"
        selector = ctk.CTkSegmentedButton(
            ventana,
            values=[entrada, salida],
            font=("Segoe UI", 13, "bold"),
            height=36,
            corner_radius=6,
            fg_color=COLOR_PANEL_SECUNDARIO,
            selected_color=COLOR_TICKET_HEADER_AZUL,
            selected_hover_color=COLOR_ACCION_HOVER,
            unselected_color=COLOR_PANEL_SECUNDARIO,
            unselected_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
        )
        selector.set(entrada if tipo == "entrada" else salida)
        selector.pack(fill="x", padx=20, pady=(0, 12))

        placeholder = "Cantidad. Ej. 1.5" if es_granel else "Cantidad. Ej. 10"
        ent_cantidad = ctk.CTkEntry(
            ventana, placeholder_text=placeholder, font=("Segoe UI", 15), height=40
        )
        ent_cantidad.pack(fill="x", padx=20, pady=(0, 16))
        ent_cantidad.focus_set()

        def procesar_ajuste(event=None):
            try:
                cantidad = parse_cantidad(ent_cantidad.get().strip())
                if cantidad <= 0:
                    raise ValueError("La cantidad debe ser mayor a 0.")
                actualizar_stock(codigo, cantidad if selector.get() == entrada else -cantidad)
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)
                return
            ventana.destroy()
            self.cargar_pantalla_inventario()
            self.cargar_tabla_inventario()

        Boton(
            ventana, "Guardar Movimiento", procesar_ajuste, "guardar", "primario", height=44
        ).pack(fill="x", padx=20)
        ventana.bind("<Return>", procesar_ajuste)
        ventana.bind("<Escape>", lambda e: ventana.destroy())
