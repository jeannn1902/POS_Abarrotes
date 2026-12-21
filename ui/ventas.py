"""Módulo de interfaz para [F1] Ventas, ticket sincronizado y modales de cobro."""

import sqlite3
from decimal import Decimal
from tkinter import messagebox, ttk

import customtkinter as ctk

from core.caja import obtener_turno_actual
from core.dinero import parse_pesos
from core.inventario import actualizar_stock
from core.productos import buscar_por_codigo, obtener_todos_los_productos
from core.tickets import formatear_ticket, guardar_ticket_txt, imprimir_ticket_windows
from core.ventas import procesar_venta
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_ACCION_SECUNDARIA,
    COLOR_AZUL,
    COLOR_AZUL_HOVER,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_CAMPO,
    COLOR_FONDO,
    COLOR_NARANJA,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_TARJETA_CAMBIO,
    COLOR_TARJETA_EFECTIVO,
    COLOR_TARJETA_TOTAL,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_TICKET_FILA_AZUL_IMPAR,
    COLOR_TICKET_FILA_AZUL_PAR,
    COLOR_TICKET_FILA_IMPAR,
    COLOR_TICKET_FILA_PAR,
    COLOR_TICKET_FILA_VERDE_IMPAR,
    COLOR_TICKET_FILA_VERDE_PAR,
    COLOR_VERDE,
    COLOR_VERDE_HOVER,
)


class VentasMixin:
    """Agrupa la vista de ventas, sincronización del ticket y modales de cobro."""

    def crear_modulo_ventas(self):
        self.frame_ventas = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_ventas.grid_columnconfigure(0, weight=1)
        self.frame_ventas.grid_rowconfigure(0, weight=0)
        self.frame_ventas.grid_rowconfigure(1, weight=1)
        self.frame_ventas.grid_rowconfigure(2, weight=0)

        self.frame_busqueda = ctk.CTkFrame(
            self.frame_ventas,
            fg_color=COLOR_PANEL,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_busqueda.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self.frame_busqueda_top = ctk.CTkFrame(self.frame_busqueda, fg_color="transparent")
        self.frame_busqueda_top.pack(fill="x", padx=12, pady=(6, 2))

        ctk.CTkLabel(
            self.frame_busqueda_top,
            text="Código del Producto:",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(side="left", padx=(0, 10))
        self.entrada_codigo = ctk.CTkEntry(
            self.frame_busqueda_top,
            placeholder_text="Escanea o escribe el código...",
            font=("Segoe UI", 15),
            height=40,
            corner_radius=10,
            border_color=COLOR_BORDE,
            fg_color=COLOR_CAMPO,
        )
        self.entrada_codigo.pack(side="left", fill="x", expand=True)
        self.entrada_codigo.bind("<Return>", self.escaneo_codigo)
        ctk.CTkButton(
            self.frame_busqueda_top,
            text="✔ ENTER - Agregar Producto",
            command=self.escaneo_codigo,
            height=36,
            width=205,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDE,
            fg_color=COLOR_ACCION_SECUNDARIA,
            hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left", padx=(10, 0))

        self.frame_acciones = ctk.CTkFrame(self.frame_busqueda, fg_color="transparent")
        self.frame_acciones.pack(fill="x", padx=12, pady=(0, 6))
        botones_herramientas = [
            ("[INS] Varios", self.modal_articulo_varios, COLOR_ACCION_SECUNDARIA),
            ("[F10] Buscar", self.buscar_articulo_modal, COLOR_ACCION_SECUNDARIA),
            (
                "[F5] Cambiar cantidad",
                self.cambiar_cantidad_seleccionada,
                COLOR_ACCION_SECUNDARIA,
            ),
            (
                "[F7] Entradas",
                lambda: self.modal_movimiento_stock("entrada"),
                COLOR_ACCION_SECUNDARIA,
            ),
            (
                "[F8] Salidas",
                lambda: self.modal_movimiento_stock("salida"),
                COLOR_ACCION_SECUNDARIA,
            ),
            ("[DEL] Borrar Art.", self.borrar_articulo_seleccionado, "#C2414D"),
        ]

        for columna in range(len(botones_herramientas)):
            self.frame_acciones.grid_columnconfigure(columna, weight=1, uniform="acciones")

        for columna, (texto, comando, color) in enumerate(botones_herramientas):
            ctk.CTkButton(
                self.frame_acciones,
                text=texto,
                command=comando,
                height=34,
                corner_radius=10,
                border_width=1,
                border_color=COLOR_BORDE,
                fg_color=color,
                hover_color="#A5313C" if color == "#C2414D" else COLOR_ACCION_HOVER,
                font=("Segoe UI", 11, "bold"),
                text_color=COLOR_TEXTO,
            ).grid(row=0, column=columna, sticky="ew", padx=6, pady=1)

        self.frame_ticket = ctk.CTkFrame(
            self.frame_ventas,
            fg_color=COLOR_PANEL,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_ticket.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0, 7))
        self.frame_ticket.grid_columnconfigure(0, weight=1)
        self.frame_ticket.grid_rowconfigure(1, weight=1)

        self.frame_ticket_header = ctk.CTkFrame(self.frame_ticket, fg_color="transparent")
        self.frame_ticket_header.grid(row=0, column=0, sticky="ew", padx=29, pady=(3, 2))
        ctk.CTkLabel(
            self.frame_ticket_header,
            text="Ticket 1",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(side="left")
        self.lbl_cant_articulos = ctk.CTkLabel(
            self.frame_ticket_header,
            text="0 productos en la venta actual",
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_AZUL,
        )
        self.lbl_cant_articulos.pack(side="right")

        self.frame_tabla = ctk.CTkFrame(self.frame_ticket, fg_color="transparent")
        self.frame_tabla.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.frame_tabla.grid_columnconfigure(1, weight=1)
        self.frame_tabla.grid_rowconfigure(0, weight=1)

        self.tabla_codigo = ttk.Treeview(
            self.frame_tabla,
            columns=("codigo",),
            show="headings",
            style="TicketAzul.Treeview",
        )
        self.tabla_centro = ttk.Treeview(
            self.frame_tabla,
            columns=("descripcion", "precio", "cantidad"),
            show="headings",
            style="Ticket.Treeview",
        )
        self.tabla_importe = ttk.Treeview(
            self.frame_tabla,
            columns=("importe",),
            show="headings",
            style="TicketVerde.Treeview",
        )
        self.tabla_existencia = ttk.Treeview(
            self.frame_tabla,
            columns=("existencia",),
            show="headings",
            style="Ticket.Treeview",
        )
        self.tabla = self.tabla_centro
        self._tablas_ticket = (
            self.tabla_codigo,
            self.tabla_centro,
            self.tabla_importe,
            self.tabla_existencia,
        )

        self.tabla_codigo.tag_configure(
            "fila_par", background=COLOR_TICKET_FILA_AZUL_PAR, foreground=COLOR_TEXTO
        )
        self.tabla_codigo.tag_configure(
            "fila_impar", background=COLOR_TICKET_FILA_AZUL_IMPAR, foreground=COLOR_TEXTO
        )
        self.tabla_centro.tag_configure(
            "fila_par", background=COLOR_TICKET_FILA_PAR, foreground=COLOR_TEXTO
        )
        self.tabla_centro.tag_configure(
            "fila_impar", background=COLOR_TICKET_FILA_IMPAR, foreground=COLOR_TEXTO
        )
        self.tabla_importe.tag_configure(
            "fila_par", background=COLOR_TICKET_FILA_VERDE_PAR, foreground=COLOR_TEXTO
        )
        self.tabla_importe.tag_configure(
            "fila_impar", background=COLOR_TICKET_FILA_VERDE_IMPAR, foreground=COLOR_TEXTO
        )
        self.tabla_existencia.tag_configure(
            "fila_par", background=COLOR_TICKET_FILA_PAR, foreground=COLOR_TEXTO
        )
        self.tabla_existencia.tag_configure(
            "fila_impar", background=COLOR_TICKET_FILA_IMPAR, foreground=COLOR_TEXTO
        )

        self.tabla_codigo.heading("codigo", text="CÓDIGO", anchor="w")
        self.tabla_codigo.column("codigo", width=165, minwidth=155, anchor="w", stretch=False)

        self.tabla_centro.heading("descripcion", text="DESCRIPCIÓN DEL PRODUCTO", anchor="w")
        self.tabla_centro.heading("precio", text="PRECIO VENTA", anchor="w")
        self.tabla_centro.heading("cantidad", text="CANTIDAD", anchor="w")
        self.tabla_centro.column("descripcion", width=350, minwidth=270, anchor="w", stretch=True)
        self.tabla_centro.column("precio", width=185, minwidth=175, anchor="w", stretch=False)
        self.tabla_centro.column("cantidad", width=150, minwidth=140, anchor="w", stretch=False)

        self.tabla_importe.heading("importe", text="IMPORTE", anchor="w")
        self.tabla_importe.column("importe", width=180, minwidth=170, anchor="w", stretch=False)

        self.tabla_existencia.heading("existencia", text="EXISTENCIA", anchor="w")
        self.tabla_existencia.column(
            "existencia", width=180, minwidth=170, anchor="w", stretch=False
        )

        scroll = ttk.Scrollbar(
            self.frame_tabla, orient="vertical", command=self._desplazar_tablas_ticket
        )
        self.tabla_codigo.configure(yscrollcommand=scroll.set)

        self.tabla_codigo.grid(row=0, column=0, sticky="nsew")
        self.tabla_centro.grid(row=0, column=1, sticky="nsew")
        self.tabla_importe.grid(row=0, column=2, sticky="nsew")
        self.tabla_existencia.grid(row=0, column=3, sticky="nsew")
        scroll.grid(row=0, column=4, sticky="ns")

        for _tv in self._tablas_ticket:
            _tv.bind("<MouseWheel>", self._rueda_tablas_ticket)
            _tv.bind(
                "<<TreeviewSelect>>",
                lambda e, origen=_tv: self._sincronizar_seleccion_ticket(origen),
            )

        self.frame_cobro = ctk.CTkFrame(
            self.frame_ventas,
            fg_color=COLOR_PANEL,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_cobro.grid(row=2, column=0, sticky="ew", pady=(0, 0))
        self.frame_cobro.grid_columnconfigure(0, weight=20)
        self.frame_cobro.grid_columnconfigure(1, weight=25)
        self.frame_cobro.grid_columnconfigure(2, weight=20)
        self.frame_cobro.grid_columnconfigure(3, weight=23)

        ctk.CTkLabel(
            self.frame_cobro,
            text="Resumen de cobro",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=14, pady=(6, 0))

        self.frame_total = ctk.CTkFrame(
            self.frame_cobro,
            fg_color=COLOR_TARJETA_TOTAL,
            corner_radius=10,
            border_width=1,
            border_color="#C8E8D4",
        )
        self.frame_total.grid(row=1, column=0, sticky="ew", padx=(12, 6), pady=(5, 8))
        ctk.CTkLabel(
            self.frame_total,
            text="TOTAL A PAGAR",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(pady=(5, 0))
        self.lbl_total = ctk.CTkLabel(
            self.frame_total,
            text="$0.00",
            font=("Segoe UI", 20, "bold"),
            text_color=COLOR_VERDE,
        )
        self.lbl_total.pack(pady=(0, 3))

        self.frame_efectivo = ctk.CTkFrame(
            self.frame_cobro,
            fg_color=COLOR_TARJETA_EFECTIVO,
            corner_radius=10,
            border_width=1,
            border_color="#C9DCF6",
        )
        self.frame_efectivo.grid(row=1, column=1, sticky="ew", padx=6, pady=(5, 8))
        ctk.CTkLabel(
            self.frame_efectivo,
            text="EFECTIVO RECIBIDO",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(pady=(5, 0))
        self.entrada_efectivo = ctk.CTkEntry(
            self.frame_efectivo,
            placeholder_text="$ 0.00",
            font=("Segoe UI", 15, "bold"),
            height=28,
            justify="center",
            corner_radius=8,
            fg_color=COLOR_CAMPO,
            border_color=COLOR_BORDE,
            border_width=1,
        )
        self.entrada_efectivo.pack(fill="x", padx=9, pady=(2, 4))
        self.entrada_efectivo.bind("<KeyRelease>", self.calcular_cambio_en_vivo)

        self.frame_cambio = ctk.CTkFrame(
            self.frame_cobro,
            fg_color=COLOR_TARJETA_CAMBIO,
            corner_radius=10,
            border_width=1,
            border_color="#F3D8AE",
        )
        self.frame_cambio.grid(row=1, column=2, sticky="ew", padx=6, pady=(5, 8))
        ctk.CTkLabel(
            self.frame_cambio,
            text="CAMBIO",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(pady=(5, 0))
        self.lbl_cambio = ctk.CTkLabel(
            self.frame_cambio,
            text="$0.00",
            font=("Segoe UI", 20, "bold"),
            text_color=COLOR_NARANJA,
        )
        self.lbl_cambio.pack(pady=(0, 3))

        self.btn_cobrar = ctk.CTkButton(
            self.frame_cobro,
            text="[F12] COBRAR VENTA",
            command=self.cobrar_venta,
            corner_radius=10,
            border_width=1,
            border_color="#1B6849",
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_VERDE,
            hover_color=COLOR_VERDE_HOVER,
            text_color="#FFFFFF",
        )
        self.btn_cobrar.grid(row=1, column=3, sticky="nsew", padx=(6, 12), pady=(5, 8))

    def modal_movimiento_stock(self, tipo):
        ventana = ctk.CTkToplevel(self)
        titulo = "Entrada de mercancía" if tipo == "entrada" else "Salida de mercancía"
        ventana.title(titulo)
        ventana.geometry("420x270")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()
        ctk.CTkLabel(
            ventana,
            text=titulo,
            font=("Segoe UI", 17, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 12))
        ent_codigo = ctk.CTkEntry(
            ventana, placeholder_text="Código de barras", height=38, font=("Segoe UI", 13)
        )
        ent_codigo.pack(fill="x", padx=20, pady=6)
        ent_cantidad = ctk.CTkEntry(
            ventana, placeholder_text="Cantidad", height=38, font=("Segoe UI", 13)
        )
        ent_cantidad.pack(fill="x", padx=20, pady=6)

        def guardar_movimiento(event=None):
            codigo = ent_codigo.get().strip()
            try:
                cantidad = int(ent_cantidad.get().strip())
                if not codigo or cantidad <= 0:
                    raise ValueError("Ingresa un código válido y una cantidad mayor a 0.")

                producto = buscar_por_codigo(codigo)
                if producto is None:
                    return messagebox.showwarning(
                        "No encontrado", "Verifica el código.", parent=ventana
                    )

                ajuste = cantidad if tipo == "entrada" else -cantidad
                actualizar_stock(codigo, ajuste)
                messagebox.showinfo(
                    "Registrado",
                    f"{titulo}: {producto['nombre']}\nCantidad: {cantidad}",
                    parent=ventana,
                )
                ventana.destroy()
                if hasattr(self, "tabla_ctrl_inv"):
                    self.cargar_pantalla_inventario(self.ent_buscar_ctrl_inv.get().strip())
                if hasattr(self, "tabla_inv"):
                    self.cargar_tabla_inventario()
                self.entrada_codigo.focus_set()
            except ValueError as e:
                messagebox.showerror("Dato inválido", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Registrar",
            command=guardar_movimiento,
            height=40,
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
        ).pack(fill="x", padx=20, pady=(12, 18))
        ventana.bind("<Return>", guardar_movimiento)
        ent_codigo.focus_set()

    def escaneo_codigo(self, event=None):
        codigo = self.entrada_codigo.get().strip()
        self.entrada_codigo.delete(0, "end")
        if not codigo:
            return

        prod = buscar_por_codigo(codigo)
        if not prod:
            messagebox.showwarning("No encontrado", f"Código '{codigo}' no registrado.")
            self.entrada_codigo.focus_set()
            return

        cant_en_carrito = sum(
            item["cantidad"] for item in self.lineas_ticket if item["codigo"] == prod["codigo"]
        )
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

        precio_decimal = parse_pesos(prod["precio_venta"])
        self.lineas_ticket.append(
            {
                "codigo": prod["codigo"],
                "nombre": prod["nombre"],
                "precio": precio_decimal,
                "cantidad": 1,
                "importe": precio_decimal,
                "stock": prod["stock"],
            }
        )
        self.actualizar_tabla_y_totales()

    def _desplazar_tablas_ticket(self, *args):
        for tv in self._tablas_ticket:
            tv.yview(*args)

    def _rueda_tablas_ticket(self, event):
        pasos = -1 if event.delta > 0 else 1
        for tv in self._tablas_ticket:
            tv.yview_scroll(pasos, "units")
        return "break"

    def _sincronizar_seleccion_ticket(self, origen):
        if self._sync_seleccion_ticket:
            return
        self._sync_seleccion_ticket = True
        try:
            seleccion = origen.selection()
            for tv in self._tablas_ticket:
                if tv is not origen and tv.selection() != seleccion:
                    tv.selection_set(seleccion)
        finally:
            self.after_idle(self._liberar_sync_seleccion)

    def _liberar_sync_seleccion(self):
        self._sync_seleccion_ticket = False

    def actualizar_tabla_y_totales(self):
        for tv in self._tablas_ticket:
            for fila in tv.get_children():
                tv.delete(fila)
        total = Decimal("0.00")
        cantidad_productos = 0
        for indice, item in enumerate(self.lineas_ticket):
            etiqueta = "fila_par" if indice % 2 == 0 else "fila_impar"
            iid = str(indice)
            self.tabla_codigo.insert("", "end", iid=iid, tags=(etiqueta,), values=(item["codigo"],))
            self.tabla_centro.insert(
                "",
                "end",
                iid=iid,
                tags=(etiqueta,),
                values=(item["nombre"], f"${item['precio']:.2f}", item["cantidad"]),
            )
            self.tabla_importe.insert(
                "", "end", iid=iid, tags=(etiqueta,), values=(f"${item['importe']:.2f}",)
            )
            self.tabla_existencia.insert(
                "", "end", iid=iid, tags=(etiqueta,), values=(item.get("stock", "-"),)
            )
            total += item["importe"]
            cantidad_productos += item["cantidad"]

        self.lbl_total.configure(text=f"${total:.2f}")
        self.lbl_cant_articulos.configure(text=f"{cantidad_productos} productos")
        self.calcular_cambio_en_vivo()

    def calcular_cambio_en_vivo(self, event=None):
        if not self.lineas_ticket:
            self.lbl_cambio.configure(text="$0.00")
            return

        total_a_pagar = sum((item["importe"] for item in self.lineas_ticket), Decimal("0.00"))
        texto_pago = self.entrada_efectivo.get().replace("$", "").replace(",", "").strip()

        if not texto_pago:
            self.lbl_cambio.configure(text="$0.00", text_color=COLOR_NARANJA)
            return

        try:
            pago_decimal = parse_pesos(texto_pago)
            cambio = pago_decimal - total_a_pagar
            self.lbl_cambio.configure(
                text=f"${cambio:.2f}" if cambio >= 0 else "$0.00",
                text_color=COLOR_VERDE if cambio >= 0 else COLOR_NARANJA,
            )
        except ValueError:
            self.lbl_cambio.configure(text="$0.00", text_color=COLOR_NARANJA)

    def modal_articulo_varios(self):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Artículo Varios")
        ventana.geometry("350x280")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Cobrar Artículo Varios",
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(pady=(15, 10))
        ctk.CTkLabel(ventana, text="Monto a cobrar ($):", font=("Segoe UI", 12)).pack(
            anchor="w", padx=20
        )
        ent_precio = ctk.CTkEntry(ventana, font=("Segoe UI", 14), height=35)
        ent_precio.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(ventana, text="Descripción (Opcional):", font=("Segoe UI", 12)).pack(
            anchor="w", padx=20
        )
        ent_desc = ctk.CTkEntry(
            ventana,
            placeholder_text="Ej. Dulces sueltos",
            font=("Segoe UI", 14),
            height=35,
        )
        ent_desc.pack(fill="x", padx=20, pady=(0, 15))

        def agregar_varios(event=None):
            try:
                precio = parse_pesos(ent_precio.get().strip())
                if precio <= 0:
                    raise ValueError
                desc = ent_desc.get().strip() or "ARTICULO VARIOS"

                self.lineas_ticket.append(
                    {
                        "codigo": "VARIOS",
                        "nombre": desc,
                        "precio": precio,
                        "cantidad": 1,
                        "importe": precio,
                        "stock": "∞",
                    }
                )
                self.actualizar_tabla_y_totales()
                ventana.destroy()
                self.entrada_codigo.focus_set()
            except ValueError:
                messagebox.showerror("Error", "Ingresa un monto válido mayor a 0.")

        ctk.CTkButton(
            ventana, text="Agregar a Venta", command=agregar_varios, fg_color=COLOR_AZUL
        ).pack(fill="x", padx=20)
        ent_precio.focus_set()
        ventana.bind("<Return>", agregar_varios)

    def cobrar_venta(self, event=None):
        if not self.lineas_ticket:
            return messagebox.showwarning("Vacio", "No hay productos.")

        if obtener_turno_actual() is None:
            abrir = messagebox.askyesno(
                "Turno cerrado",
                "No hay un turno de caja abierto.\n¿Deseas abrir un turno ahora para poder cobrar?",
            )
            if abrir:
                self.modal_abrir_turno()
            return

        total_a_pagar = sum((item["importe"] for item in self.lineas_ticket), Decimal("0.00"))

        try:
            efectivo = parse_pesos(
                self.entrada_efectivo.get().replace("$", "").replace(",", "").strip() or 0
            )
        except ValueError:
            return messagebox.showerror("Error", "Efectivo inválido.")

        if efectivo < total_a_pagar:
            return messagebox.showerror("Insuficiente", "Efectivo menor al total.")

        self.modal_confirmacion_cobro(total_a_pagar, efectivo, efectivo - total_a_pagar)

    def modal_confirmacion_cobro(self, total, efectivo, cambio):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Confirmar Cobro")
        self.update_idletasks()
        pos_x = self.winfo_x() + (self.winfo_width() // 2) - 225
        pos_y = self.winfo_y() + (self.winfo_height() // 2) - 150
        ventana.geometry(f"450x300+{pos_x}+{pos_y}")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()
        ventana.focus_force()

        def cobrar_con_ticket(e=None):
            self.finalizar_venta_real(total, efectivo, cambio, True, ventana)
            return "break"

        def cobrar_sin_ticket(e=None):
            self.finalizar_venta_real(total, efectivo, cambio, False, ventana)
            return "break"

        ctk.CTkLabel(
            ventana,
            text="Confirmación de Venta",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(pady=(20, 10))
        fr = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=4)
        fr.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(
            fr,
            text=f"Total: ${total:.2f}",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_VERDE,
        ).pack(pady=4)
        ctk.CTkLabel(fr, text=f"Efectivo: ${efectivo:.2f}", font=("Segoe UI", 10)).pack(pady=2)
        ctk.CTkLabel(
            fr,
            text=f"Cambio: ${cambio:.2f}",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_NARANJA,
        ).pack(pady=4)

        fb = ctk.CTkFrame(ventana, fg_color="transparent")
        fb.pack(fill="x", padx=20, pady=15)
        fb.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            fb,
            text="[F1] CON Ticket",
            command=cobrar_con_ticket,
            fg_color=COLOR_AZUL,
            height=45,
        ).grid(row=0, column=0, padx=5, sticky="ew")
        ctk.CTkButton(
            fb,
            text="[F2] SIN Ticket",
            command=cobrar_sin_ticket,
            fg_color=COLOR_PANEL_SECUNDARIO,
            height=45,
        ).grid(row=0, column=1, padx=5, sticky="ew")

        ventana.bind("<F1>", cobrar_con_ticket)
        ventana.bind("<F2>", cobrar_sin_ticket)
        ventana.bind("<Escape>", lambda e: ventana.destroy())

    def finalizar_venta_real(self, total, efectivo, cambio, con_ticket, ventana):
        try:
            venta = procesar_venta(self.lineas_ticket, efectivo)
            ticket_id = venta["id_venta"]
            fecha = venta["fecha"]
            ct = venta["productos"]
            total = venta["total"]
            efectivo = venta["efectivo"]
            cambio = venta["cambio"]

            self.lineas_ticket.clear()
            self.entrada_efectivo.delete(0, "end")
            self.actualizar_tabla_y_totales()
            ventana.destroy()

            if con_ticket:
                self.generar_ticket_impresion(ticket_id, fecha, ct, total, efectivo, cambio)
            else:
                messagebox.showinfo("Éxito", f"Venta: #{ticket_id}\nCambio: ${cambio:.2f}")
        except (ValueError, OSError, sqlite3.Error) as error:
            messagebox.showerror("Error al cobrar", str(error), parent=ventana)

    def generar_ticket_impresion(self, ticket_id, fecha, carrito, total, efectivo, cambio):
        ticket = {
            "id_venta": ticket_id,
            "fecha": fecha,
            "productos": carrito,
            "total": total,
            "efectivo": efectivo,
            "cambio": cambio,
        }
        texto_ticket = formatear_ticket(ticket)

        vt = ctk.CTkToplevel(self)
        vt.title(f"Ticket #{ticket_id}")
        vt.geometry("410x640")
        vt.configure(fg_color=COLOR_FONDO)
        vt.transient(self)

        tb = ctk.CTkTextbox(
            vt,
            font=("Consolas", 13),
            fg_color="#F0F0F0",
            text_color="#000000",
        )
        tb.pack(fill="both", expand=True, padx=12, pady=(12, 8))
        tb.insert("1.0", texto_ticket)
        tb.configure(state="disabled")

        frame_botones = ctk.CTkFrame(vt, fg_color="transparent")
        frame_botones.pack(fill="x", padx=12, pady=(0, 12))
        frame_botones.grid_columnconfigure((0, 1), weight=1)

        def guardar_txt():
            try:
                ruta = guardar_ticket_txt(ticket)
                messagebox.showinfo(
                    "Ticket guardado",
                    f"Archivo guardado en:\n{ruta}",
                    parent=vt,
                )
            except OSError as error:
                messagebox.showerror("Error al guardar", str(error), parent=vt)

        def imprimir_txt():
            try:
                ruta = guardar_ticket_txt(ticket)
                imprimir_ticket_windows(ruta)
            except (OSError, FileNotFoundError) as error:
                messagebox.showerror("Error al imprimir", str(error), parent=vt)

        ctk.CTkButton(
            frame_botones,
            text="Guardar .txt",
            command=guardar_txt,
            height=40,
            corner_radius=10,
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
            font=("Segoe UI", 13, "bold"),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            frame_botones,
            text="Imprimir",
            command=imprimir_txt,
            height=40,
            corner_radius=10,
            fg_color=COLOR_VERDE,
            hover_color=COLOR_VERDE_HOVER,
            font=("Segoe UI", 13, "bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        vt.bind("<Escape>", lambda e: vt.destroy())

    def borrar_articulo_seleccionado(self, event=None):
        if self.modulo_actual != "ventas":
            return

        foco = self.focus_get()
        if foco is not None and foco.winfo_class() in ("Entry", "TEntry", "Text"):
            return

        sel = self.tabla_codigo.selection()
        if not sel:
            return

        indice = self.tabla_codigo.index(sel[0])
        self.lineas_ticket.pop(indice)
        self.actualizar_tabla_y_totales()

    def cambiar_cantidad_seleccionada(self, event=None):
        sel = self.tabla_codigo.selection()
        if not sel:
            return messagebox.showinfo("Selección", "Selecciona un producto.")

        indice = self.tabla_codigo.index(sel[0])
        item = self.lineas_ticket[indice]
        cdg = str(item["codigo"])
        val = ctk.CTkInputDialog(text="Nueva cantidad:", title="Modificar").get_input()
        if not val:
            return

        try:
            nc = int(val)
            if nc <= 0:
                return messagebox.showerror("Error", "Debe ser mayor a 0.")

            prod = buscar_por_codigo(cdg)
            if prod and nc > prod["stock"] and cdg != "VARIOS":
                return messagebox.showwarning("Stock", f"Insuficiente. Disp: {prod['stock']}")

            item["cantidad"] = nc
            item["importe"] = item["precio"] * nc
            self.actualizar_tabla_y_totales()
        except ValueError:
            messagebox.showerror("Error", "Número inválido.")

    def buscar_articulo_modal(self, event=None):
        v = ctk.CTkToplevel(self)
        v.title("Buscar")
        v.geometry("760x520")
        v.configure(fg_color=COLOR_FONDO)
        v.transient(self)
        v.grab_set()

        ctk.CTkLabel(
            v,
            text="Buscar producto",
            font=("Segoe UI", 22, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 4))

        ent = ctk.CTkEntry(
            v,
            placeholder_text="Escribe nombre o código...",
            font=("Segoe UI", 15),
            height=44,
        )
        ent.pack(fill="x", padx=20, pady=(6, 12))

        fr = ctk.CTkFrame(v, fg_color=COLOR_PANEL)
        fr.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tb = ttk.Treeview(
            fr,
            columns=("codigo", "nombre", "precio", "stock"),
            show="headings",
            style="Buscar.Treeview",
        )

        columnas = [
            ("codigo", "CÓDIGO", 130, "center"),
            ("nombre", "PRODUCTO", 340, "w"),
            ("precio", "PRECIO", 120, "e"),
            ("stock", "STOCK", 90, "center"),
        ]
        for col, txt, w, ancla in columnas:
            tb.heading(col, text=txt, anchor=ancla)
            tb.column(col, width=w, minwidth=80, anchor=ancla, stretch=(col == "nombre"))

        tb.pack(fill="both", expand=True, padx=10, pady=10)
        prods = obtener_todos_los_productos()

        def cargar(f=""):
            for row in tb.get_children():
                tb.delete(row)

            filtro = f.lower()
            for p in prods:
                if filtro in str(p["nombre"]).lower() or filtro in str(p["codigo"]).lower():
                    tb.insert(
                        "",
                        "end",
                        iid=str(p["codigo"]),
                        values=(
                            p["codigo"],
                            p["nombre"],
                            f"${float(p['precio_venta']):.2f}",
                            p["stock"],
                        ),
                    )

        cargar()
        ent.bind("<KeyRelease>", lambda e: cargar(ent.get().strip()))

        def sel(e=None):
            if not tb.selection():
                return

            cdg = tb.selection()[0]
            v.destroy()
            self.entrada_codigo.delete(0, "end")
            self.entrada_codigo.insert(0, cdg)
            self.escaneo_codigo()

        tb.bind("<Double-1>", sel)
        v.bind("<Return>", sel)
        ent.focus_set()
