# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# FECHA: 10 de noviembre del 2026
# ARCHIVO: interfaz_pos.py
# ======================================================================
from datetime import datetime
from decimal import Decimal
from tkinter import messagebox, ttk

import customtkinter as ctk

from logica_pos import (
    actualizar_producto,
    actualizar_stock,
    agregar_producto,
    buscar_por_codigo,
    centavos,
    eliminar_producto,
    obtener_todos_los_productos,
    procesar_venta,
)

# ======================================================================
# CONFIGURACIÓN VISUAL
# ======================================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COLOR_FONDO = "#111827"
COLOR_SIDEBAR = "#172033"
COLOR_PANEL = "#202C3D"
COLOR_PANEL_SECUNDARIO = "#2D3B50"
COLOR_CAMPO = "#182334"

COLOR_AZUL = "#3978F6"
COLOR_AZUL_HOVER = "#2D65D8"
COLOR_CYAN = "#38BDF8"

COLOR_VERDE = "#16A765"
COLOR_VERDE_HOVER = "#128653"

COLOR_ROJO = "#E05252"
COLOR_NARANJA = "#F4A62A"

COLOR_TEXTO = "#F8FAFC"
COLOR_TEXTO_SECUNDARIO = "#C1CDDC"
COLOR_BORDE = "#46566D"

# ======================================================================
# CLASE PRINCIPAL
# ======================================================================

class VentanaPOS(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("POS_Abarrotes | Punto de Venta")
        self.geometry("1280x800")
        self.minsize(1050, 650)
        self.configure(fg_color=COLOR_FONDO)
        self.after(100, lambda: self.state("zoomed"))
        
        self.lineas_ticket = []
        self.modulo_actual = "ventas"
        
        self.configurar_estilos_tabla()
        self.configurar_distribucion()
        self.crear_area_principal()
        self.crear_modulos()
        self.mostrar_modulo("ventas")
        self.configurar_atajos()

    def configurar_estilos_tabla(self):
        estilo = ttk.Style(self)
        estilo.theme_use("default")
        estilo.configure("Treeview", background=COLOR_PANEL, foreground=COLOR_TEXTO, fieldbackground=COLOR_PANEL, borderwidth=0, rowheight=32, font=("Segoe UI", 10))
        estilo.configure("Treeview.Heading", background="#3A4B63", foreground="#FFFFFF", borderwidth=0, relief="flat", padding=(9, 8), font=("Segoe UI", 10, "bold"))
        estilo.map("Treeview", background=[("selected", "#285DB5")], foreground=[("selected", "#FFFFFF")])
        estilo.map("Treeview.Heading", background=[("active", "#465A76")])
        estilo.configure("Vertical.TScrollbar", background=COLOR_PANEL_SECUNDARIO, troughcolor=COLOR_PANEL, bordercolor=COLOR_PANEL, arrowcolor=COLOR_TEXTO_SECUNDARIO, relief="flat", borderwidth=0)
        estilo.map("Vertical.TScrollbar", background=[("active", COLOR_BORDE)])

    def configurar_distribucion(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def crear_area_principal(self):
        self.area_principal = ctk.CTkFrame(self, fg_color=COLOR_FONDO, corner_radius=0)
        self.area_principal.grid(row=0, column=0, sticky="nsew", padx=5, pady=4)
        self.area_principal.grid_columnconfigure(0, weight=1)
        self.area_principal.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(self.area_principal, fg_color=COLOR_PANEL, corner_radius=7, height=38)
        self.header.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.frame_nav_top = ctk.CTkFrame(self.header, fg_color="transparent")
        self.frame_nav_top.pack(side="left", padx=7, pady=4)

        self.botones_nav = {}
        opciones = [("ventas", "▦  [F1] Ventas"), ("productos", "▤  [F2] Productos"), ("inventario", "▥  [F3] Inventario"), ("corte", "▧  [F4] Corte")]
        for modulo, texto in opciones:
            boton = ctk.CTkButton(
                self.frame_nav_top, text=texto, height=30, width=132, corner_radius=7, font=("Segoe UI", 11, "bold"),
                fg_color="transparent", hover_color=COLOR_PANEL_SECUNDARIO, text_color=COLOR_TEXTO_SECUNDARIO,
                command=lambda m=modulo: self.mostrar_modulo(m)
            )
            boton.pack(side="left", padx=2)
            self.botones_nav[modulo] = boton

        self.lbl_estado = ctk.CTkLabel(self.header, text="● Sistema activo local", font=("Segoe UI", 12, "bold"), text_color=COLOR_VERDE)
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

    # ==================================================================
    # MÓDULO DE VENTAS [F1]
    # ==================================================================
    def crear_modulo_ventas(self):
        self.frame_ventas = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_ventas.grid_columnconfigure(0, weight=1)
        self.frame_ventas.grid_rowconfigure(0, weight=0)
        self.frame_ventas.grid_rowconfigure(1, weight=1)
        self.frame_ventas.grid_rowconfigure(2, weight=0)

        self.frame_busqueda = ctk.CTkFrame(self.frame_ventas, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_busqueda.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.frame_busqueda_top = ctk.CTkFrame(self.frame_busqueda, fg_color="transparent")
        self.frame_busqueda_top.pack(fill="x", padx=7, pady=(5, 2))

        ctk.CTkLabel(self.frame_busqueda_top, text="Código del Producto:", font=("Segoe UI", 9, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 10))
        self.entrada_codigo = ctk.CTkEntry(self.frame_busqueda_top, placeholder_text="Escanea o escribe el código...", font=("Segoe UI", 12), height=29, corner_radius=7, border_color=COLOR_BORDE, fg_color=COLOR_CAMPO)
        self.entrada_codigo.pack(side="left", fill="x", expand=True)
        self.entrada_codigo.bind("<Return>", self.escaneo_codigo)
        ctk.CTkButton(self.frame_busqueda_top, text="✔ ENTER - Agregar Producto", command=self.escaneo_codigo, height=29, width=175, corner_radius=7, fg_color=COLOR_PANEL_SECUNDARIO, hover_color="#465A76", text_color=COLOR_TEXTO, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(10, 0))

        self.frame_acciones = ctk.CTkFrame(self.frame_busqueda, fg_color="transparent")
        self.frame_acciones.pack(fill="x", padx=7, pady=(0, 5))
        botones_herramientas = [("[INS] Varios", self.modal_articulo_varios, COLOR_PANEL_SECUNDARIO), ("[F10] Buscar", self.buscar_articulo_modal, COLOR_AZUL), ("[F5] Cambiar cantidad", self.cambiar_cantidad_seleccionada, COLOR_PANEL_SECUNDARIO), ("[F7] Entradas", lambda: self.modal_movimiento_stock("entrada"), COLOR_PANEL_SECUNDARIO), ("[F8] Salidas", lambda: self.modal_movimiento_stock("salida"), COLOR_PANEL_SECUNDARIO), ("[DEL] Borrar Art.", self.borrar_articulo_seleccionado, "#B83F4B")]
        
        for texto, comando, color in botones_herramientas:
            ctk.CTkButton(self.frame_acciones, text=texto, command=comando, height=25, width=125, corner_radius=7, fg_color=color, hover_color=COLOR_AZUL_HOVER if color == COLOR_AZUL else ("#8F343D" if color == "#A94444" else "#465A76"), font=("Segoe UI", 9, "bold"), text_color=COLOR_TEXTO).pack(side="left", padx=(0, 8))

        self.frame_ticket = ctk.CTkFrame(self.frame_ventas, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_ticket.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0, 7))
        self.frame_ticket.grid_columnconfigure(0, weight=1)
        self.frame_ticket.grid_rowconfigure(1, weight=1)

        self.frame_ticket_header = ctk.CTkFrame(self.frame_ticket, fg_color="transparent")
        self.frame_ticket_header.grid(row=0, column=0, sticky="ew", padx=7, pady=(4, 3))
        ctk.CTkLabel(self.frame_ticket_header, text="Ticket 1", font=("Segoe UI", 11, "bold"), text_color=COLOR_TEXTO).pack(side="left")
        self.lbl_cant_articulos = ctk.CTkLabel(self.frame_ticket_header, text="0 productos en la venta actual", font=("Segoe UI", 9, "bold"), text_color=COLOR_AZUL)
        self.lbl_cant_articulos.pack(side="right")

        self.frame_tabla = ctk.CTkFrame(self.frame_ticket, fg_color="transparent")
        self.frame_tabla.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 5))
        self.frame_tabla.grid_columnconfigure(0, weight=1)
        self.frame_tabla.grid_rowconfigure(0, weight=1)

        columnas = ("codigo", "descripcion", "precio", "cantidad", "importe", "existencia")
        self.tabla = ttk.Treeview(self.frame_tabla, columns=columnas, show="headings")
        self.tabla.tag_configure("fila_par", background="#202C3D", foreground="#F8FAFC")
        self.tabla.tag_configure("fila_impar", background="#26354A", foreground="#F8FAFC")
        
        encabezados = {"codigo": "CÓDIGO", "descripcion": "DESCRIPCIÓN DEL PRODUCTO", "precio": "PRECIO VENTA", "cantidad": "CANT.", "importe": "IMPORTE", "existencia": "EXISTENCIA"}
        for columna, texto in encabezados.items(): 
            self.tabla.heading(columna, text=texto)

        self.tabla.column("codigo", width=105, minwidth=85, anchor="center", stretch=False)
        self.tabla.column("descripcion", width=230, minwidth=140, anchor="w", stretch=True)
        self.tabla.column("precio", width=100, minwidth=80, anchor="e", stretch=False)
        self.tabla.column("cantidad", width=70, minwidth=60, anchor="center", stretch=False)
        self.tabla.column("importe", width=100, minwidth=90, anchor="e", stretch=False)
        self.tabla.column("existencia", width=90, minwidth=80, anchor="center", stretch=False)
        
        scroll = ttk.Scrollbar(self.frame_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.frame_cobro = ctk.CTkFrame(self.frame_ventas, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_cobro.grid(row=2, column=0, sticky="ew", pady=(0, 0))
        self.frame_cobro.grid_columnconfigure(0, weight=20)
        self.frame_cobro.grid_columnconfigure(1, weight=25)
        self.frame_cobro.grid_columnconfigure(2, weight=20)
        self.frame_cobro.grid_columnconfigure(3, weight=23)

        ctk.CTkLabel(self.frame_cobro, text="Resumen de cobro", font=("Segoe UI", 10, "bold"), text_color=COLOR_TEXTO).grid(row=0, column=0, columnspan=4, sticky="w", padx=12, pady=(6, 0))
        
        self.frame_total = ctk.CTkFrame(self.frame_cobro, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        self.frame_total.grid(row=1, column=0, sticky="ew", padx=(10, 6), pady=7)
        ctk.CTkLabel(self.frame_total, text="TOTAL A PAGAR", font=("Segoe UI", 9, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 1))
        self.lbl_total = ctk.CTkLabel(self.frame_total, text="$0.00", font=("Segoe UI", 21, "bold"), text_color=COLOR_VERDE)
        self.lbl_total.pack(pady=(0, 5))

        self.frame_efectivo = ctk.CTkFrame(self.frame_cobro, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        self.frame_efectivo.grid(row=1, column=1, sticky="ew", padx=6, pady=7)
        ctk.CTkLabel(self.frame_efectivo, text="EFECTIVO RECIBIDO", font=("Segoe UI", 9, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 1))
        self.entrada_efectivo = ctk.CTkEntry(self.frame_efectivo, placeholder_text="$ 0.00", font=("Segoe UI", 16, "bold"), height=29, justify="center", corner_radius=7, fg_color=COLOR_CAMPO, border_color=COLOR_BORDE, border_width=1)
        self.entrada_efectivo.pack(fill="x", padx=9, pady=(0, 5))
        self.entrada_efectivo.bind("<KeyRelease>", self.calcular_cambio_en_vivo)

        self.frame_cambio = ctk.CTkFrame(self.frame_cobro, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        self.frame_cambio.grid(row=1, column=2, sticky="ew", padx=6, pady=7)
        ctk.CTkLabel(self.frame_cambio, text="CAMBIO", font=("Segoe UI", 9, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 1))
        self.lbl_cambio = ctk.CTkLabel(self.frame_cambio, text="$0.00", font=("Segoe UI", 21, "bold"), text_color=COLOR_NARANJA)
        self.lbl_cambio.pack(pady=(0, 5))

        self.btn_cobrar = ctk.CTkButton(self.frame_cobro, text="[F12] COBRAR VENTA", command=self.cobrar_venta, height=55, corner_radius=7, font=("Segoe UI", 12, "bold"), fg_color=COLOR_VERDE, hover_color=COLOR_VERDE_HOVER, text_color="#FFFFFF")
        self.btn_cobrar.grid(row=1, column=3, sticky="ew", padx=(6, 10), pady=7)

    def modal_movimiento_stock(self, tipo):
        ventana = ctk.CTkToplevel(self)
        titulo = "Entrada de mercancía" if tipo == "entrada" else "Salida de mercancía"
        ventana.title(titulo); ventana.geometry("420x270"); ventana.configure(fg_color=COLOR_FONDO); ventana.transient(self); ventana.grab_set()
        ctk.CTkLabel(ventana, text=titulo, font=("Segoe UI", 17, "bold"), text_color=COLOR_TEXTO).pack(anchor="w", padx=20, pady=(18, 12))
        ent_codigo = ctk.CTkEntry(ventana, placeholder_text="Código de barras", height=38, font=("Segoe UI", 13)); ent_codigo.pack(fill="x", padx=20, pady=6)
        ent_cantidad = ctk.CTkEntry(ventana, placeholder_text="Cantidad", height=38, font=("Segoe UI", 13)); ent_cantidad.pack(fill="x", padx=20, pady=6)

        def guardar_movimiento(event=None):
            codigo = ent_codigo.get().strip()
            try:
                cantidad = int(ent_cantidad.get().strip())
                if not codigo or cantidad <= 0: raise ValueError
                producto = buscar_por_codigo(codigo)
                if producto is None: return messagebox.showwarning("No encontrado", "Verifica el código.", parent=ventana)
                ajuste = cantidad if tipo == "entrada" else -cantidad
                actualizar_stock(codigo, ajuste)
                messagebox.showinfo("Registrado", f"{titulo}: {producto['nombre']}\nCantidad: {cantidad}", parent=ventana)
                ventana.destroy()
                if hasattr(self, "tabla_ctrl_inv"): self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip())
                if hasattr(self, "tabla_inv"): self.cargar_tabla_inventario()
                self.entrada_codigo.focus_set()
            except ValueError as e:
                messagebox.showerror("Dato inválido", str(e), parent=ventana)

        ctk.CTkButton(ventana, text="Registrar", command=guardar_movimiento, height=40, fg_color=COLOR_AZUL, hover_color=COLOR_AZUL_HOVER).pack(fill="x", padx=20, pady=(12, 18))
        ventana.bind("<Return>", guardar_movimiento); ent_codigo.focus_set()

    # ==================================================================
    # MÓDULO DE PRODUCTOS [F2]
    # ==================================================================
    def crear_modulo_productos(self):
        self.frame_productos_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_productos_modulo.grid_columnconfigure(0, weight=3)
        self.frame_productos_modulo.grid_columnconfigure(1, weight=7)
        self.frame_productos_modulo.grid_rowconfigure(0, weight=1)

        self.frame_form_prod = ctk.CTkScrollableFrame(self.frame_productos_modulo, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_form_prod.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ctk.CTkLabel(self.frame_form_prod, text="Datos del Producto", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXTO).pack(anchor="w", padx=10, pady=(15, 10))

        def crear_campo(padre, titulo, placeholder):
            ctk.CTkLabel(padre, text=titulo, font=("Segoe UI", 10, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(anchor="w", padx=10, pady=(8, 2))
            entrada = ctk.CTkEntry(padre, placeholder_text=placeholder, font=("Segoe UI", 14), height=40, corner_radius=8, fg_color=COLOR_PANEL_SECUNDARIO, border_color=COLOR_BORDE)
            entrada.pack(fill="x", padx=10, pady=(0, 5))
            return entrada

        self.ent_prod_codigo = crear_campo(self.frame_form_prod, "CÓDIGO DE BARRAS", "Ej. 75010001")
        self.ent_prod_nombre = crear_campo(self.frame_form_prod, "NOMBRE / DESCRIPCIÓN", "Ej. Sabritas Sal 45g")
        self.ent_prod_pcompra = crear_campo(self.frame_form_prod, "PRECIO DE COMPRA ($)", "0.00")
        self.ent_prod_pventa = crear_campo(self.frame_form_prod, "PRECIO DE VENTA ($)", "0.00")
        self.ent_prod_stock = crear_campo(self.frame_form_prod, "STOCK INICIAL", "0")

        self.btn_guardar_prod = ctk.CTkButton(self.frame_form_prod, text="Guardar Producto", command=self.guardar_nuevo_producto, height=45, corner_radius=8, font=("Segoe UI", 14, "bold"), fg_color=COLOR_AZUL, hover_color=COLOR_AZUL_HOVER)
        self.btn_guardar_prod.pack(fill="x", padx=10, pady=(25, 10))
        self.btn_limpiar_prod = ctk.CTkButton(self.frame_form_prod, text="Limpiar Campos", command=self.limpiar_formulario_producto, height=38, corner_radius=8, font=("Segoe UI", 10), fg_color="transparent", border_width=1, text_color=COLOR_TEXTO_SECUNDARIO, hover_color=COLOR_PANEL_SECUNDARIO)
        self.btn_limpiar_prod.pack(fill="x", padx=10, pady=(0, 15))

        self.frame_tabla_prod = ctk.CTkFrame(self.frame_productos_modulo, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_tabla_prod.grid(row=0, column=1, sticky="nsew")
        self.frame_tabla_prod.grid_rowconfigure(1, weight=1)
        self.frame_tabla_prod.grid_columnconfigure(0, weight=1)

        self.frame_busqueda_prod = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_busqueda_prod.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        self.ent_buscar_inv = ctk.CTkEntry(self.frame_busqueda_prod, placeholder_text="Buscar producto por nombre o código...", font=("Segoe UI", 14), height=40, corner_radius=8, fg_color=COLOR_PANEL_SECUNDARIO, border_color=COLOR_BORDE)
        self.ent_buscar_inv.pack(fill="x")
        self.ent_buscar_inv.bind("<KeyRelease>", lambda e: self.cargar_tabla_inventario(self.ent_buscar_inv.get().strip()))

        self.frame_tree_prod = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_tree_prod.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))
        self.frame_tree_prod.grid_columnconfigure(0, weight=1)
        self.frame_tree_prod.grid_rowconfigure(0, weight=1)

        self.tabla_inv = ttk.Treeview(self.frame_tree_prod, columns=("codigo", "nombre", "pcompra", "pventa", "stock"), show="headings")
        self.tabla_inv.heading("codigo", text="CÓDIGO"); self.tabla_inv.heading("nombre", text="NOMBRE DEL PRODUCTO"); self.tabla_inv.heading("pcompra", text="P. COMPRA"); self.tabla_inv.heading("pventa", text="P. VENTA"); self.tabla_inv.heading("stock", text="STOCK")
        self.tabla_inv.column("codigo", width=100, minwidth=80); self.tabla_inv.column("nombre", width=250, minwidth=150); self.tabla_inv.column("pcompra", width=90, anchor="e"); self.tabla_inv.column("pventa", width=90, anchor="e"); self.tabla_inv.column("stock", width=70, anchor="center")
        scroll_inv = ttk.Scrollbar(self.frame_tree_prod, orient="vertical", command=self.tabla_inv.yview)
        self.tabla_inv.configure(yscrollcommand=scroll_inv.set)
        self.tabla_inv.grid(row=0, column=0, sticky="nsew"); scroll_inv.grid(row=0, column=1, sticky="ns")

        self.frame_botones_inv = ctk.CTkFrame(self.frame_tabla_prod, fg_color="transparent")
        self.frame_botones_inv.grid(row=2, column=0, sticky="e", padx=20, pady=(0, 20))
        self.btn_editar_prod = ctk.CTkButton(self.frame_botones_inv, text="Editar Seleccionado", command=self.cargar_producto_para_editar, height=38, corner_radius=7, font=("Segoe UI", 10, "bold"), fg_color=COLOR_PANEL_SECUNDARIO, hover_color="#465A76")
        self.btn_editar_prod.pack(side="left", padx=(0, 10))
        self.btn_eliminar_prod = ctk.CTkButton(self.frame_botones_inv, text="Eliminar Seleccionado", command=self.eliminar_producto_inventario, height=38, corner_radius=7, font=("Segoe UI", 10, "bold"), fg_color="#512C35", hover_color="#713541")
        self.btn_eliminar_prod.pack(side="left")
        self.cargar_tabla_inventario()

    # ==================================================================
    # MÓDULO DE INVENTARIO [F3]
    # ==================================================================
    def crear_modulo_inventario(self):
        self.frame_inventario_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_inventario_modulo.grid_columnconfigure(0, weight=1)
        self.frame_inventario_modulo.grid_rowconfigure(1, weight=1)
        
        self.frame_kpis_inv = ctk.CTkFrame(self.frame_inventario_modulo, fg_color="transparent")
        self.frame_kpis_inv.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.frame_kpis_inv.grid_columnconfigure((0, 1, 2), weight=1)

        def crear_tarjeta_kpi(padre, col, titulo, color_valor):
            frame = ctk.CTkFrame(padre, fg_color=COLOR_PANEL, corner_radius=4)
            frame.grid(row=0, column=col, sticky="ew", padx=6 if col == 1 else 0)
            ctk.CTkLabel(frame, text=titulo, font=("Segoe UI", 10, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(pady=(14, 2))
            lbl_val = ctk.CTkLabel(frame, text="0", font=("Segoe UI", 21, "bold"), text_color=color_valor)
            lbl_val.pack(pady=(0, 14))
            return lbl_val

        self.lbl_kpi_total_prods = crear_tarjeta_kpi(self.frame_kpis_inv, 0, "TOTAL DE PRODUCTOS", COLOR_TEXTO)
        self.lbl_kpi_stock_ok = crear_tarjeta_kpi(self.frame_kpis_inv, 1, "STOCK SUFICIENTE", COLOR_VERDE)
        self.lbl_kpi_stock_bajo = crear_tarjeta_kpi(self.frame_kpis_inv, 2, "STOCK BAJO / AGOTADO (≤ 5)", COLOR_ROJO)

        self.frame_panel_inv = ctk.CTkFrame(self.frame_inventario_modulo, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_panel_inv.grid(row=1, column=0, sticky="nsew")
        self.frame_panel_inv.grid_rowconfigure(1, weight=1)
        self.frame_panel_inv.grid_columnconfigure(0, weight=1)

        self.frame_top_inv_ctrl = ctk.CTkFrame(self.frame_panel_inv, fg_color="transparent")
        self.frame_top_inv_ctrl.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        self.frame_top_inv_ctrl.grid_columnconfigure(0, weight=1)

        self.ent_buscar_ctrl_inv = ctk.CTkEntry(self.frame_top_inv_ctrl, placeholder_text="Filtrar inventario por nombre o código...", font=("Segoe UI", 14), height=40, corner_radius=8, fg_color=COLOR_PANEL_SECUNDARIO, border_color=COLOR_BORDE)
        self.ent_buscar_ctrl_inv.grid(row=0, column=0, sticky="ew", padx=(0, 15))

        self.btn_ajustar_stock = ctk.CTkButton(self.frame_top_inv_ctrl, text="+/- Entrada / Salida Manual", command=self.modal_ajustar_stock, height=40, corner_radius=8, font=("Segoe UI", 10, "bold"), fg_color=COLOR_AZUL, hover_color=COLOR_AZUL_HOVER)
        self.btn_ajustar_stock.grid(row=0, column=1)

        self.frame_tree_ctrl = ctk.CTkFrame(self.frame_panel_inv, fg_color="transparent")
        self.frame_tree_ctrl.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 15))
        self.frame_tree_ctrl.grid_columnconfigure(0, weight=1)
        self.frame_tree_ctrl.grid_rowconfigure(0, weight=1)

        cols_ctrl = ("codigo", "nombre", "precio", "stock", "estado")
        self.tabla_ctrl_inv = ttk.Treeview(self.frame_tree_ctrl, columns=cols_ctrl, show="headings")
        self.tabla_ctrl_inv.heading("codigo", text="CÓDIGO"); self.tabla_ctrl_inv.heading("nombre", text="PRODUCTO"); self.tabla_ctrl_inv.heading("precio", text="P. VENTA"); self.tabla_ctrl_inv.heading("stock", text="EXISTENCIAS"); self.tabla_ctrl_inv.heading("estado", text="ESTADO DE STOCK")
        self.tabla_ctrl_inv.column("codigo", width=110); self.tabla_ctrl_inv.column("nombre", width=260); self.tabla_ctrl_inv.column("precio", width=100, anchor="e"); self.tabla_ctrl_inv.column("stock", width=100, anchor="center"); self.tabla_ctrl_inv.column("estado", width=140, anchor="center")

        scroll_ctrl = ttk.Scrollbar(self.frame_tree_ctrl, orient="vertical", command=self.tabla_ctrl_inv.yview)
        self.tabla_ctrl_inv.configure(yscrollcommand=scroll_ctrl.set)
        self.tabla_ctrl_inv.grid(row=0, column=0, sticky="nsew")
        scroll_ctrl.grid(row=0, column=1, sticky="ns")

        self.ent_buscar_ctrl_inv.bind("<KeyRelease>", lambda e: self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip()))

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
            elif st <= 5:
                estado = "⚡ STOCK BAJO"
                stock_critico += 1
            else:
                estado = "✓ NORMAL"
                stock_ok += 1

            nombre = str(p.get("nombre", ""))
            codigo = str(p.get("codigo", ""))

            if filtro in nombre.casefold() or filtro in codigo.casefold():
                self.tabla_ctrl_inv.insert("", "end", values=(p["codigo"], p["nombre"], f"${float(p['precio_venta']):.2f}", st, estado))

        self.lbl_kpi_total_prods.configure(text=str(len(productos)))
        self.lbl_kpi_stock_ok.configure(text=str(stock_ok))
        self.lbl_kpi_stock_bajo.configure(text=str(stock_critico))

    def modal_ajustar_stock(self):
        seleccion = self.tabla_ctrl_inv.selection()
        if not seleccion:
            messagebox.showwarning("Selección requerida", "Selecciona un producto de la tabla.")
            return

        valores = self.tabla_ctrl_inv.item(seleccion[0])["values"]
        codigo, nombre, stock_actual = str(valores[0]), str(valores[1]), int(valores[3])

        ventana = ctk.CTkToplevel(self)
        ventana.title(f"Ajustar Stock - {nombre}")
        ventana.geometry("460x380")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self); ventana.grab_set()

        ctk.CTkLabel(ventana, text="Ajuste Manual de Inventario", font=("Segoe UI", 18, "bold"), text_color=COLOR_TEXTO).pack(padx=20, pady=(20, 4), anchor="w")
        frame_info = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        frame_info.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkLabel(frame_info, text=f"Stock Actual: {stock_actual} unidades", font=("Segoe UI", 10, "bold"), text_color=COLOR_AZUL).pack(pady=10)

        seg_tipo = ctk.CTkSegmentedButton(ventana, values=["+ Entrada (Surtido)", "- Salida (Merma)"], font=("Segoe UI", 10))
        seg_tipo.set("+ Entrada (Surtido)")
        seg_tipo.pack(fill="x", padx=20, pady=(0, 15))

        ent_cantidad = ctk.CTkEntry(ventana, placeholder_text="Cantidad. Ej. 10", font=("Segoe UI", 14), height=40, fg_color=COLOR_PANEL_SECUNDARIO, border_color=COLOR_BORDE)
        ent_cantidad.pack(fill="x", padx=20, pady=(0, 20))
        ent_cantidad.focus_set()

        def procesar_ajuste():
            try:
                cant = int(ent_cantidad.get().strip())
                if cant <= 0: return messagebox.showerror("Error", "Mayor a 0.")
                es_entrada = "+" in seg_tipo.get()
                cantidad_ajuste = cant if es_entrada else -cant
                actualizar_stock(codigo, cantidad_ajuste)
                ventana.destroy()
                self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip())
                self.cargar_tabla_inventario()
            except ValueError:
                messagebox.showerror("Error", "Ingresa cantidad válida.")

        ctk.CTkButton(ventana, text="Guardar Movimiento", command=procesar_ajuste, height=45, corner_radius=8, font=("Segoe UI", 10, "bold"), fg_color=COLOR_AZUL, hover_color=COLOR_AZUL_HOVER).pack(fill="x", padx=20, pady=(0, 15))
        ventana.bind("<Return>", lambda e: procesar_ajuste())

    # ==================================================================
    # MÓDULO DE CORTE DE CAJA [F4]
    # ==================================================================
    def crear_modulo_corte(self):
        self.frame_corte_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_corte_modulo.grid_columnconfigure(0, weight=1)
        self.frame_corte_modulo.grid_rowconfigure(1, weight=1)

        self.frame_kpis_corte = ctk.CTkFrame(self.frame_corte_modulo, fg_color="transparent")
        self.frame_kpis_corte.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.frame_kpis_corte.grid_columnconfigure((0, 1, 2), weight=1)

        def crear_tarjeta_corte(padre, col, titulo, color_valor):
            frame = ctk.CTkFrame(padre, fg_color=COLOR_PANEL, corner_radius=4)
            frame.grid(row=0, column=col, sticky="ew", padx=6 if col == 1 else 0)
            ctk.CTkLabel(frame, text=titulo, font=("Segoe UI", 10, "bold"), text_color=COLOR_TEXTO_SECUNDARIO).pack(pady=(14, 2))
            lbl_val = ctk.CTkLabel(frame, text="$0.00", font=("Segoe UI", 21, "bold"), text_color=color_valor)
            lbl_val.pack(pady=(0, 14))
            return lbl_val

        self.lbl_kpi_total_ventas = crear_tarjeta_corte(self.frame_kpis_corte, 0, "TOTAL VENDIDO EN TURNO", COLOR_VERDE)
        self.lbl_kpi_num_ventas = crear_tarjeta_corte(self.frame_kpis_corte, 1, "TICKETS COBRADOS", COLOR_AZUL)
        self.lbl_kpi_ticket_prom = crear_tarjeta_corte(self.frame_kpis_corte, 2, "TICKET PROMEDIO", COLOR_NARANJA)

        self.frame_panel_corte = ctk.CTkFrame(self.frame_corte_modulo, fg_color=COLOR_PANEL, corner_radius=4)
        self.frame_panel_corte.grid(row=1, column=0, sticky="nsew")
        self.frame_panel_corte.grid_rowconfigure(1, weight=1)
        self.frame_panel_corte.grid_columnconfigure(0, weight=1)

        self.frame_top_corte = ctk.CTkFrame(self.frame_panel_corte, fg_color="transparent")
        self.frame_top_corte.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        self.frame_top_corte.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.frame_top_corte, text="Historial de Ventas Registradas", font=("Segoe UI", 12, "bold"), text_color=COLOR_TEXTO).grid(row=0, column=0, sticky="w")
        self.btn_generar_corte = ctk.CTkButton(self.frame_top_corte, text="Realizar Arqueo / Corte de Caja", command=self.realizar_corte_caja, height=40, corner_radius=8, font=("Segoe UI", 10, "bold"), fg_color=COLOR_VERDE, hover_color=COLOR_VERDE_HOVER)
        self.btn_generar_corte.grid(row=0, column=1, sticky="e")

        self.frame_tree_corte = ctk.CTkFrame(self.frame_panel_corte, fg_color="transparent")
        self.frame_tree_corte.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 15))
        self.frame_tree_corte.grid_columnconfigure(0, weight=1)
        self.frame_tree_corte.grid_rowconfigure(0, weight=1)

        cols_corte = ("id_venta", "fecha", "articulos", "total", "efectivo", "cambio")
        self.tabla_corte = ttk.Treeview(self.frame_tree_corte, columns=cols_corte, show="headings")

        self.tabla_corte.heading("id_venta", text="TICKET #"); self.tabla_corte.heading("fecha", text="FECHA Y HORA"); self.tabla_corte.heading("articulos", text="ARTÍCULOS"); self.tabla_corte.heading("total", text="TOTAL"); self.tabla_corte.heading("efectivo", text="EFECTIVO"); self.tabla_corte.heading("cambio", text="CAMBIO")
        self.tabla_corte.column("id_venta", width=120, anchor="center"); self.tabla_corte.column("fecha", width=190, anchor="center"); self.tabla_corte.column("articulos", width=100, anchor="center"); self.tabla_corte.column("total", width=120, anchor="center"); self.tabla_corte.column("efectivo", width=120, anchor="center"); self.tabla_corte.column("cambio", width=120, anchor="center")

        scroll_corte = ttk.Scrollbar(self.frame_tree_corte, orient="vertical", command=self.tabla_corte.yview)
        self.tabla_corte.configure(yscrollcommand=scroll_corte.set)
        self.tabla_corte.grid(row=0, column=0, sticky="nsew")
        scroll_corte.grid(row=0, column=1, sticky="ns")

    def cargar_pantalla_corte(self):
        for fila in self.tabla_corte.get_children():
            self.tabla_corte.delete(fila)
        from logica_pos import cargar_ventas
        ventas = cargar_ventas()
        total_acumulado = Decimal("0.00")
        num_tickets = len(ventas)
        
        for v in ventas:
            monto_total = centavos(v.get("total", 0))
            monto_efectivo = centavos(v.get("efectivo", 0))
            monto_cambio = centavos(v.get("cambio", 0))
            total_acumulado += monto_total
            lista_prods = v.get("productos", v.get("items", v.get("carrito", [])))
            num_items = sum(int(item.get("cantidad", 1)) for item in lista_prods)
            self.tabla_corte.insert("", "0", values=(f"#{v.get('id_venta', '---')}", v.get("fecha", "N/A"), f"{num_items} pzs", f"${monto_total:.2f}", f"${monto_efectivo:.2f}", f"${monto_cambio:.2f}"))
            
        promedio = (total_acumulado / num_tickets) if num_tickets > 0 else Decimal("0.00")
        self.lbl_kpi_total_ventas.configure(text=f"${total_acumulado:.2f}")
        self.lbl_kpi_num_ventas.configure(text=str(num_tickets))
        self.lbl_kpi_ticket_prom.configure(text=f"${promedio:.2f}")

    def realizar_corte_caja(self):
        from logica_pos import cargar_ventas
        ventas = cargar_ventas()
        if not ventas:
            messagebox.showinfo("Corte de Caja", "No hay ventas registradas.")
            return
        total = sum((centavos(v.get("total", 0)) for v in ventas), Decimal("0.00"))
        if messagebox.askyesno("Confirmar Corte", f"Ventas: {len(ventas)}\nIngreso: ${total:.2f}\n¿Cerrar turno?"):
            messagebox.showinfo("Corte Exitoso", "Arqueo realizado correctamente.")

    # ==================================================================
    # LÓGICA DEL MÓDULO DE PRODUCTOS
    # ==================================================================
    def cargar_tabla_inventario(self, filtro=""):
        for fila in self.tabla_inv.get_children():
            self.tabla_inv.delete(fila)
        productos = obtener_todos_los_productos()
        filtro = filtro.casefold()
        for p in productos:
            if filtro in str(p.get("nombre", "")).casefold() or filtro in str(p.get("codigo", "")).casefold():
                self.tabla_inv.insert("", "end", values=(p["codigo"], p["nombre"], f"${float(p['precio_compra']):.2f}", f"${float(p['precio_venta']):.2f}", p["stock"]))

    def limpiar_formulario_producto(self):
        self.ent_prod_codigo.configure(state="normal") 
        self.ent_prod_codigo.delete(0, "end")
        self.ent_prod_nombre.delete(0, "end")
        self.ent_prod_pcompra.delete(0, "end")
        self.ent_prod_pventa.delete(0, "end")
        self.ent_prod_stock.delete(0, "end")
        self.ent_prod_codigo.focus_set()

    def guardar_nuevo_producto(self):
        codigo, nombre = self.ent_prod_codigo.get().strip(), self.ent_prod_nombre.get().strip()
        pcompra, pventa = self.ent_prod_pcompra.get().strip(), self.ent_prod_pventa.get().strip()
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
        if not seleccion: return
        codigo, nombre = self.tabla_inv.item(seleccion[0])["values"][0:2]
        if messagebox.askyesno("Confirmar", f"¿Eliminar '{nombre}'?"):
            try:
                eliminar_producto(str(codigo))
                self.cargar_tabla_inventario()
            except ValueError as e:
                messagebox.showerror("Error", str(e))

    def cargar_producto_para_editar(self):
        seleccion = self.tabla_inv.selection()
        if not seleccion: return
        valores = self.tabla_inv.item(seleccion[0])["values"]
        self.limpiar_formulario_producto()
        self.ent_prod_codigo.insert(0, str(valores[0]))
        self.ent_prod_nombre.insert(0, str(valores[1]))
        self.ent_prod_pcompra.insert(0, str(valores[2]).replace("$", "").strip())
        self.ent_prod_pventa.insert(0, str(valores[3]).replace("$", "").strip())
        self.ent_prod_stock.insert(0, str(valores[4]))
        self.ent_prod_codigo.configure(state="disabled")

    # ==================================================================
    # ATAJOS DE TECLADO Y NAVEGACIÓN
    # ==================================================================
    def configurar_atajos(self):
        self.bind("<F1>", lambda e: self.mostrar_modulo("ventas"))
        self.bind("<F2>", lambda e: self.mostrar_modulo("productos"))
        self.bind("<F3>", lambda e: self.mostrar_modulo("inventario"))
        self.bind("<F4>", lambda e: self.mostrar_modulo("corte"))
        self.bind("<F5>", self.cambiar_cantidad_seleccionada)
        self.bind("<F7>", lambda e: self.modal_movimiento_stock("entrada"))
        self.bind("<F8>", lambda e: self.modal_movimiento_stock("salida"))
        self.bind("<F10>", self.buscar_articulo_modal)
        self.bind("<F12>", self.cobrar_venta)
        self.bind("<Insert>", lambda e: self.modal_articulo_varios())
        self.bind("<Delete>", self.borrar_articulo_seleccionado)

    def mostrar_modulo(self, nombre_modulo):
        self.modulo_actual = nombre_modulo
        modulos = {"ventas": self.frame_ventas, "productos": self.frame_productos_modulo, "inventario": self.frame_inventario_modulo, "corte": self.frame_corte_modulo}
        for frame in modulos.values(): frame.grid_forget()
        for modulo, boton in self.botones_nav.items():
            if modulo == nombre_modulo:
                boton.configure(fg_color=COLOR_AZUL, text_color="#FFFFFF")
            else:
                boton.configure(fg_color="transparent", text_color=COLOR_TEXTO_SECUNDARIO)
        modulos[nombre_modulo].grid(row=0, column=0, sticky="nsew")
        if nombre_modulo == "ventas": self.entrada_codigo.focus_set()
        elif nombre_modulo == "productos": self.cargar_tabla_inventario()
        elif nombre_modulo == "inventario": self.cargar_pantalla_inventario()
        elif nombre_modulo == "corte": self.cargar_pantalla_corte()

    # ==================================================================
    # LÓGICA DE VENTAS (USANDO DECIMAL)
    # ==================================================================
    def escaneo_codigo(self, event=None):
        codigo = self.entrada_codigo.get().strip()
        self.entrada_codigo.delete(0, "end")
        if not codigo: return

        prod = buscar_por_codigo(codigo)
        if not prod:
            messagebox.showwarning("No encontrado", f"Código '{codigo}' no registrado.")
            self.entrada_codigo.focus_set()
            return

        cant_en_carrito = sum(item["cantidad"] for item in self.lineas_ticket if item["codigo"] == prod["codigo"])
        if cant_en_carrito + 1 > prod["stock"]:
            messagebox.showwarning("Stock", f"Stock insuficiente. Disponible: {prod['stock']}")
            self.entrada_codigo.focus_set()
            return

        for item in self.lineas_ticket:
            if item["codigo"] == prod["codigo"]:
                item["cantidad"] += 1
                item["importe"] = item["precio"] * item["cantidad"]
                self.actualizar_tabla_y_totales()
                return

        precio_decimal = centavos(prod["precio_venta"])
        self.lineas_ticket.append({
            "codigo": prod["codigo"],
            "nombre": prod["nombre"],
            "precio": precio_decimal,
            "cantidad": 1,
            "importe": precio_decimal,
            "stock": prod["stock"]
        })
        self.actualizar_tabla_y_totales()

    def actualizar_tabla_y_totales(self):
        for fila in self.tabla.get_children(): self.tabla.delete(fila)
        total = Decimal("0.00")
        cantidad_productos = 0
        for indice, item in enumerate(self.lineas_ticket):
            etiqueta = "fila_par" if indice % 2 == 0 else "fila_impar"
            self.tabla.insert("", "end", tags=(etiqueta,), values=(
                item["codigo"], item["nombre"], f"${item['precio']:.2f}",
                item["cantidad"], f"${item['importe']:.2f}", item.get("stock", "-")
            ))
            total += item["importe"]
            cantidad_productos += item["cantidad"]
            
        self.lbl_total.configure(text=f"${total:.2f}")
        self.lbl_cant_articulos.configure(text=f"{cantidad_productos} productos")
        self.calcular_cambio_en_vivo()

    def calcular_cambio_en_vivo(self, event=None):
        if not self.lineas_ticket:
            self.lbl_cambio.configure(text="$0.00"); return
            
        total_a_pagar = sum((item["importe"] for item in self.lineas_ticket), Decimal("0.00"))
        texto_pago = self.entrada_efectivo.get().replace("$", "").replace(",", "").strip()
        
        if not texto_pago:
            self.lbl_cambio.configure(text="$0.00", text_color=COLOR_NARANJA); return
            
        try:
            pago_decimal = centavos(texto_pago)
            cambio = pago_decimal - total_a_pagar
            self.lbl_cambio.configure(text=f"${cambio:.2f}", text_color=COLOR_VERDE if cambio >= 0 else COLOR_NARANJA)
            if cambio < 0: self.lbl_cambio.configure(text="$0.00")
        except ValueError:
            self.lbl_cambio.configure(text="$0.00", text_color=COLOR_NARANJA)

    def modal_articulo_varios(self):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Artículo Varios"); ventana.geometry("350x280"); ventana.configure(fg_color=COLOR_FONDO); ventana.transient(self); ventana.grab_set()

        ctk.CTkLabel(ventana, text="Cobrar Artículo Varios", font=("Segoe UI", 12, "bold"), text_color=COLOR_TEXTO).pack(pady=(15, 10))
        ctk.CTkLabel(ventana, text="Monto a cobrar ($):", font=("Segoe UI", 12)).pack(anchor="w", padx=20)
        ent_precio = ctk.CTkEntry(ventana, font=("Segoe UI", 14), height=35)
        ent_precio.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(ventana, text="Descripción (Opcional):", font=("Segoe UI", 12)).pack(anchor="w", padx=20)
        ent_desc = ctk.CTkEntry(ventana, placeholder_text="Ej. Dulces sueltos", font=("Segoe UI", 14), height=35)
        ent_desc.pack(fill="x", padx=20, pady=(0, 15))

        def agregar_varios(event=None):
            try:
                precio = centavos(ent_precio.get().strip())
                if precio <= 0: raise ValueError
                desc = ent_desc.get().strip() or "ARTICULO VARIOS"
                
                self.lineas_ticket.append({
                    "codigo": "VARIOS",
                    "nombre": desc,
                    "precio": precio,
                    "cantidad": 1,
                    "importe": precio,
                    "stock": "∞"
                })
                self.actualizar_tabla_y_totales()
                ventana.destroy()
                self.entrada_codigo.focus_set()
            except ValueError:
                messagebox.showerror("Error", "Ingresa un monto válido mayor a 0.")

        ctk.CTkButton(ventana, text="Agregar a Venta", command=agregar_varios, fg_color=COLOR_AZUL).pack(fill="x", padx=20)
        ent_precio.focus_set(); ventana.bind("<Return>", agregar_varios)

    def cobrar_venta(self, event=None):
        if not self.lineas_ticket: return messagebox.showwarning("Vacio", "No hay productos.")
        total_a_pagar = sum((item["importe"] for item in self.lineas_ticket), Decimal("0.00"))
        try:
            efectivo = centavos(self.entrada_efectivo.get().replace("$", "").replace(",", "").strip() or 0)
        except ValueError: return messagebox.showerror("Error", "Efectivo inválido.")
        if efectivo < total_a_pagar: return messagebox.showerror("Insuficiente", "Efectivo menor al total.")
        self.modal_confirmacion_cobro(total_a_pagar, efectivo, efectivo - total_a_pagar)

    def modal_confirmacion_cobro(self, total, efectivo, cambio):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Confirmar Cobro"); self.update_idletasks()
        ventana.geometry(f"450x300+{self.winfo_x() + (self.winfo_width()//2) - 225}+{self.winfo_y() + (self.winfo_height()//2) - 150}")
        ventana.configure(fg_color=COLOR_FONDO); ventana.transient(self); ventana.grab_set(); ventana.focus_force()

        def cobrar_con_ticket(e=None): self.finalizar_venta_real(total, efectivo, cambio, True, ventana); return "break"
        def cobrar_sin_ticket(e=None): self.finalizar_venta_real(total, efectivo, cambio, False, ventana); return "break"

        ctk.CTkLabel(ventana, text="Confirmación de Venta", font=("Segoe UI", 18, "bold"), text_color=COLOR_TEXTO).pack(pady=(20, 10))
        fr = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4); fr.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(fr, text=f"Total: ${total:.2f}", font=("Segoe UI", 14, "bold"), text_color=COLOR_VERDE).pack(pady=4)
        ctk.CTkLabel(fr, text=f"Efectivo: ${efectivo:.2f}", font=("Segoe UI", 10)).pack(pady=2)
        ctk.CTkLabel(fr, text=f"Cambio: ${cambio:.2f}", font=("Segoe UI", 14, "bold"), text_color=COLOR_NARANJA).pack(pady=4)

        fb = ctk.CTkFrame(ventana, fg_color="transparent"); fb.pack(fill="x", padx=20, pady=15); fb.grid_columnconfigure((0,1), weight=1)
        ctk.CTkButton(fb, text="[F1] CON Ticket", command=cobrar_con_ticket, fg_color=COLOR_AZUL, height=45).grid(row=0, column=0, padx=5, sticky="ew")
        ctk.CTkButton(fb, text="[F2] SIN Ticket", command=cobrar_sin_ticket, fg_color=COLOR_PANEL_SECUNDARIO, height=45).grid(row=0, column=1, padx=5, sticky="ew")

        ventana.bind("<F1>", cobrar_con_ticket); ventana.bind("<F2>", cobrar_sin_ticket); ventana.bind("<Escape>", lambda e: ventana.destroy())

    def finalizar_venta_real(self, total, efectivo, cambio, con_ticket, ventana):
        ticket_id = procesar_venta(self.lineas_ticket, float(total), float(efectivo), float(cambio))
        ct, fecha = list(self.lineas_ticket), datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.lineas_ticket.clear(); self.entrada_efectivo.delete(0, 'end'); self.actualizar_tabla_y_totales(); ventana.destroy()
        if con_ticket: self.generar_ticket_impresion(ticket_id, fecha, ct, total, efectivo, cambio)
        else: messagebox.showinfo("Éxito", f"Venta: #{ticket_id}\nCambio: ${cambio:.2f}")

    def generar_ticket_impresion(self, ticket_id, fecha, carrito, total, efectivo, cambio):
        vt = ctk.CTkToplevel(self)
        vt.title(f"Ticket #{ticket_id}"); vt.geometry("380x600"); vt.configure(fg_color="#FFFFFF"); vt.transient(self)
        txt = f"============= POS ABARROTES =============\nTicket: #{ticket_id}\nFecha:  {fecha}\n---------------------------------------\nCANT DESCRIPCION      PRECIO   IMPORTE \n---------------------------------------\n"
        for i in carrito:
            txt += f"{str(i['cantidad']).ljust(4)}{str(i['nombre'])[:15].ljust(16)}{f'${i["precio"]:.2f}'.rjust(8)}{f'${i["importe"]:.2f}'.rjust(9)}\n"
        txt += f"---------------------------------------\nTOTAL:                     ${total:8.2f}\nEFECTIVO:                  ${efectivo:8.2f}\nCAMBIO:                    ${cambio:8.2f}\n=======================================\n        ¡GRACIAS POR SU COMPRA!        \n"
        tb = ctk.CTkTextbox(vt, font=("Consolas", 13), fg_color="#F0F0F0", text_color="#000000"); tb.pack(fill="both", expand=True, padx=10, pady=10); tb.insert("1.0", txt); tb.configure(state="disabled")

    def borrar_articulo_seleccionado(self, event=None):
        sel = self.tabla.selection()
        if not sel: return
        cdg = str(self.tabla.item(sel[0])["values"][0])
        self.lineas_ticket = [p for p in self.lineas_ticket if str(p["codigo"]) != cdg]
        self.actualizar_tabla_y_totales()

    def cambiar_cantidad_seleccionada(self, event=None):
        sel = self.tabla.selection()
        if not sel: return messagebox.showinfo("Selección", "Selecciona un producto.")
        cdg = str(self.tabla.item(sel[0])["values"][0])
        val = ctk.CTkInputDialog(text="Nueva cantidad:", title="Modificar").get_input()
        if not val: return
        try:
            nc = int(val)
            if nc <= 0: return messagebox.showerror("Error", "Debe ser mayor a 0.")
            prod = buscar_por_codigo(cdg)
            if prod and nc > prod["stock"] and cdg != "VARIOS": return messagebox.showwarning("Stock", f"Insuficiente. Disp: {prod['stock']}")
            for item in self.lineas_ticket:
                if str(item["codigo"]) == cdg:
                    item["cantidad"], item["importe"] = nc, item["precio"] * nc
                    break
            self.actualizar_tabla_y_totales()
        except ValueError: messagebox.showerror("Error", "Número inválido.")

    def buscar_articulo_modal(self, event=None):
        v = ctk.CTkToplevel(self)
        v.title("Buscar"); v.geometry("650x480"); v.configure(fg_color=COLOR_FONDO); v.transient(self); v.grab_set()
        ctk.CTkLabel(v, text="Buscar producto", font=("Segoe UI", 22, "bold"), text_color=COLOR_TEXTO).pack(anchor="w", padx=20, pady=(20, 5))
        ent = ctk.CTkEntry(v, placeholder_text="Escribe nombre o código...", font=("Segoe UI", 10), height=42); ent.pack(fill="x", padx=20, pady=12)
        fr = ctk.CTkFrame(v, fg_color=COLOR_PANEL); fr.pack(fill="both", expand=True, padx=20, pady=(0,20))
        tb = ttk.Treeview(fr, columns=("codigo", "nombre", "precio", "stock"), show="headings")
        for col, txt, w in [("codigo", "CÓDIGO", 100), ("nombre", "PRODUCTO", 230), ("precio", "PRECIO", 100), ("stock", "STOCK", 80)]:
            tb.heading(col, text=txt); tb.column(col, width=w, anchor="e" if col=="precio" else "w" if col=="nombre" else "center")
        tb.pack(fill="both", expand=True, padx=10, pady=10)
        prods = obtener_todos_los_productos()
        def cargar(f=""):
            for row in tb.get_children(): tb.delete(row)
            for p in prods:
                if f.lower() in str(p["nombre"]).lower() or f.lower() in str(p["codigo"]).lower():
                    tb.insert("", "end", values=(p["codigo"], p["nombre"], f"${float(p['precio_venta']):.2f}", p["stock"]))
        cargar(); ent.bind("<KeyRelease>", lambda e: cargar(ent.get().strip()))
        def sel(e=None):
            if not tb.selection(): return
            cdg = str(tb.item(tb.selection()[0])["values"][0])
            v.destroy(); self.entrada_codigo.delete(0, "end"); self.entrada_codigo.insert(0, cdg); self.escaneo_codigo()
        tb.bind("<Double-1>", sel); v.bind("<Return>", sel); ent.focus_set()

if __name__ == "__main__":
    app = VentanaPOS()
    app.mainloop()