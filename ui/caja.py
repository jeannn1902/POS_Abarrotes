"""Módulo de interfaz para [F4] Corte de Caja, turnos, movimientos e historial."""

from datetime import date
from decimal import Decimal, InvalidOperation
from tkinter import messagebox, ttk

import customtkinter as ctk

from core.caja import (
    abrir_turno,
    cerrar_turno,
    listar_cortes,
    obtener_turno_actual,
    registrar_movimiento_caja,
    resumen_turno_actual,
)
from core.dinero import parse_pesos
from core.exportar import formatear_corte, guardar_reporte
from core.reportes import resumen_utilidad, utilidad_por_producto
from core.ventas import cancelar_venta, cargar_ventas
from ui.botones import Boton
from ui.componentes import crear_banda, ofrecer_impresion
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_AZUL,
    COLOR_BORDE_SUAVE,
    COLOR_FONDO,
    COLOR_NARANJA,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_ROJO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_TICKET_HEADER_AZUL,
    COLOR_VERDE,
)

ESTILO_TABLA_MODAL = "Caja.Treeview"
_MESES = (
    "ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SEPTIEMBRE OCTUBRE NOVIEMBRE DICIEMBRE"
).split()


def _pesos(importe: Decimal) -> str:
    """Formatea un importe como $1,234.50 (o -$1,234.50)."""
    signo = "-" if importe < 0 else ""
    return f"{signo}${abs(importe):,.2f}"


def _leer_importe(texto: str) -> Decimal:
    """Convierte lo escrito por el usuario a Decimal y rechaza valores como 'inf' o 'nan'."""
    try:
        importe = parse_pesos(texto)
    except InvalidOperation:
        raise ValueError("El importe debe ser numérico.") from None
    if not importe.is_finite():
        raise ValueError("El importe debe ser numérico.")
    return importe


class CajaMixin:
    """Agrupa la vista y los modales de turnos, movimientos y corte de caja."""

    # ------------------------------------------------------------------
    # Componentes reutilizables
    # ------------------------------------------------------------------
    def _crear_tarjeta_kpi(self, padre, columna, titulo, color, tamano_valor=27):
        """Crea una tarjeta de indicador y devuelve (etiqueta_titulo, etiqueta_valor)."""
        tarjeta = ctk.CTkFrame(
            padre,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        tarjeta.grid(row=0, column=columna, sticky="ew", padx=(0 if columna == 0 else 8, 0))
        lbl_titulo = ctk.CTkLabel(
            tarjeta,
            text=titulo,
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXTO_SECUNDARIO,
        )
        lbl_titulo.pack(pady=(12, 2))
        lbl_valor = ctk.CTkLabel(
            tarjeta, text="$0.00", font=("Segoe UI", tamano_valor, "bold"), text_color=color
        )
        lbl_valor.pack(pady=(0, 12))
        return lbl_titulo, lbl_valor

    def _crear_modal(self, titulo, ancho, alto):
        """Crea una ventana modal que se cierra con Escape."""
        ventana = ctk.CTkToplevel(self)
        ventana.title(titulo)
        ventana.geometry(f"{ancho}x{alto}")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()
        ventana.bind("<Escape>", lambda e: ventana.destroy())
        return ventana

    def _crear_campo(self, padre, etiqueta, placeholder):
        ctk.CTkLabel(padre, text=etiqueta, font=("Segoe UI", 12)).pack(anchor="w", padx=20)
        entrada = ctk.CTkEntry(
            padre, placeholder_text=placeholder, font=("Segoe UI", 14), height=38
        )
        entrada.pack(fill="x", padx=20, pady=(2, 10))
        return entrada

    def _crear_tabla_modal(self, padre, columnas):
        """Tabla compacta con barra de desplazamiento.

        columnas: lista de (id, encabezado, ancho, alineación, se_estira).
        """
        estilo = ttk.Style(self)
        estilo.configure(ESTILO_TABLA_MODAL, rowheight=36, font=("Segoe UI", 13))
        estilo.configure(f"{ESTILO_TABLA_MODAL}.Heading", font=("Segoe UI", 11, "bold"))

        marco = ctk.CTkFrame(padre, fg_color=COLOR_PANEL, corner_radius=12)
        marco.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        tabla = ttk.Treeview(
            marco,
            columns=[c[0] for c in columnas],
            show="headings",
            style=ESTILO_TABLA_MODAL,
        )
        for col, texto, ancho, ancla, estira in columnas:
            tabla.heading(col, text=texto, anchor=ancla)
            tabla.column(col, width=ancho, minwidth=60, anchor=ancla, stretch=estira)

        scroll = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        tabla.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scroll.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=10)
        return tabla

    def _ticket_seleccionado(self, accion):
        """Devuelve el folio del ticket seleccionado o avisa si no hay ninguno."""
        seleccion = self.tabla_corte.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selección requerida", f"Selecciona un ticket de la tabla para {accion}."
            )
            return None
        valores = self.tabla_corte.item(seleccion[0], "values")
        return str(valores[0]).lstrip("#").strip()

    def _buscar_venta(self, folio):
        ventas = cargar_ventas(incluir_canceladas=True)
        venta = next((v for v in ventas if str(v["id_venta"]) == folio), None)
        if venta is None:
            messagebox.showerror("No encontrado", f"No se encontró el ticket #{folio}.")
        return venta

    # ------------------------------------------------------------------
    # Vista principal
    # ------------------------------------------------------------------
    def crear_modulo_corte(self):
        self.frame_corte_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        modulo = self.frame_corte_modulo
        modulo.grid_columnconfigure(0, weight=1)
        modulo.grid_rowconfigure(3, weight=1)

        banda, self.lbl_titulo_corte = crear_banda(modulo, "CORTE DE CAJA")
        banda.grid(row=0, column=0, sticky="ew")

        barra = ctk.CTkFrame(modulo, fg_color="transparent")
        barra.grid(row=1, column=0, sticky="ew", pady=8)
        self.btn_generar_corte = Boton(
            barra, "Hacer corte", self.realizar_corte_caja, "guardar", "exito"
        )
        self.btn_imprimir_corte = Boton(barra, "Imprimir Corte", self.imprimir_corte, "imprimir")
        self.btn_mov_efectivo = Boton(barra, "Mov. Efectivo", self.modal_movimiento_caja, "corte")
        self.btn_reporte_utilidad = Boton(
            barra, "Reporte Utilidad", self.modal_reporte_utilidad, "reporte"
        )
        self.btn_historial_cortes = Boton(
            barra, "Historial de Cortes", self.modal_historial_cortes, "historial"
        )
        for boton in (
            self.btn_generar_corte,
            self.btn_imprimir_corte,
            self.btn_mov_efectivo,
            self.btn_reporte_utilidad,
            self.btn_historial_cortes,
        ):
            boton.configure(font=("Segoe UI", 13, "bold"))
            boton.pack(side="left", padx=(0, 8))

        self.selector_corte = ctk.CTkSegmentedButton(
            modulo,
            values=["Resumen del corte", "Tickets"],
            command=self._mostrar_vista_corte,
            height=34,
            corner_radius=6,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_PANEL_SECUNDARIO,
            selected_color=COLOR_TICKET_HEADER_AZUL,
            selected_hover_color=COLOR_ACCION_HOVER,
            unselected_color=COLOR_PANEL_SECUNDARIO,
            unselected_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
        )
        self.selector_corte.set("Resumen del corte")
        self.selector_corte.grid(row=2, column=0, sticky="w", pady=(0, 6))

        self.frame_resumen_corte = ctk.CTkScrollableFrame(
            modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_resumen_corte.grid_columnconfigure((0, 1), weight=1, uniform="corte")
        self.frame_tickets_corte = ctk.CTkFrame(
            modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self._crear_tabla_corte()
        self._crear_pie_corte()
        self._mostrar_vista_corte("Resumen del corte")

    def _mostrar_vista_corte(self, vista):
        visible, oculto = self.frame_resumen_corte, self.frame_tickets_corte
        if vista == "Tickets":
            visible, oculto = oculto, visible
        oculto.grid_forget()
        visible.grid(row=3, column=0, sticky="nsew")

    def _crear_tabla_corte(self):
        panel = self.frame_tickets_corte
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        acciones = ctk.CTkFrame(panel, fg_color="transparent")
        acciones.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=10)
        self.lbl_alcance_tickets = ctk.CTkLabel(
            acciones, text="", font=("Segoe UI", 14, "bold"), text_color=COLOR_TEXTO
        )
        self.lbl_alcance_tickets.pack(side="left")
        self.btn_cancelar_venta = Boton(
            acciones, "Cancelar Ticket", self.modal_cancelar_venta, "cancelar"
        )
        self.btn_cancelar_venta.pack(side="right")
        self.btn_reimprimir_ticket = Boton(
            acciones, "Reimprimir Ticket", self.reimprimir_ticket_seleccionado, "imprimir"
        )
        self.btn_reimprimir_ticket.pack(side="right", padx=8)

        columnas = [
            ("id_venta", "TICKET #", 120),
            ("fecha", "FECHA Y HORA", 210),
            ("articulos", "ARTÍCULOS", 120),
            ("total", "TOTAL", 120),
            ("efectivo", "EFECTIVO", 120),
            ("cambio", "CAMBIO", 120),
        ]
        self.tabla_corte = ttk.Treeview(panel, columns=[c[0] for c in columnas], show="headings")
        for col, texto, ancho in columnas:
            self.tabla_corte.heading(col, text=texto)
            self.tabla_corte.column(col, width=ancho, anchor="center")
        scroll = ttk.Scrollbar(panel, orient="vertical", command=self.tabla_corte.yview)
        self.tabla_corte.configure(yscrollcommand=scroll.set)
        self.tabla_corte.grid(row=1, column=0, sticky="nsew", padx=(14, 0), pady=(0, 14))
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 14), pady=(0, 14))
        self.tabla_corte.bind("<Double-1>", self._doble_clic_tabla_corte)

    def _doble_clic_tabla_corte(self, event):
        # Solo sobre una fila: el doble clic en el encabezado no debe reimprimir.
        if self.tabla_corte.identify_row(event.y):
            self.reimprimir_ticket_seleccionado()

    def _crear_pie_corte(self):
        pie = ctk.CTkFrame(
            self.frame_corte_modulo,
            fg_color=COLOR_PANEL_SECUNDARIO,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        pie.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        pie.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="pie")

        def dato(columna, titulo, color):
            ctk.CTkLabel(
                pie, text=titulo, font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXTO
            ).grid(row=0, column=columna, pady=(8, 0))
            valor = ctk.CTkLabel(pie, text="$0.00", font=("Segoe UI", 28, "bold"), text_color=color)
            valor.grid(row=1, column=columna, pady=(0, 8))
            return valor

        self.lbl_kpi_total_ventas = dato(0, "Ventas Totales", COLOR_VERDE)
        self.lbl_kpi_ganancia = dato(1, "Ganancia del turno", COLOR_VERDE)
        self.lbl_kpi_num_ventas = dato(2, "Tickets cobrados", COLOR_AZUL)
        self.lbl_kpi_ticket_prom = dato(3, "Ticket promedio", COLOR_NARANJA)

    def _panel_corte(self, fila, columna, titulo, renglones, total=None, vacio=""):
        """Bloque del resumen: título, renglones (concepto, valor) y total opcional."""
        panel = ctk.CTkFrame(self.frame_resumen_corte, fg_color="transparent")
        panel.grid(row=fila, column=columna, sticky="new", padx=12, pady=8)
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            panel, text=titulo, font=("Segoe UI", 19, "bold"), text_color=COLOR_TEXTO
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        if not renglones:
            ctk.CTkLabel(
                panel, text=vacio, font=("Segoe UI", 13), text_color=COLOR_TEXTO_SECUNDARIO
            ).grid(row=1, column=0, sticky="w")
        for numero, (concepto, valor) in enumerate(renglones, start=1):
            fondo = "#E3EDFB" if numero % 2 else "#EFF4FA"
            for col, texto, ancla in ((0, concepto, "w"), (1, valor, "e")):
                ctk.CTkLabel(
                    panel,
                    text=texto,
                    anchor=ancla,
                    height=30,
                    fg_color=fondo,
                    corner_radius=0,
                    font=("Segoe UI", 14, "bold" if col else "normal"),
                    text_color=COLOR_AZUL if col else COLOR_TEXTO,
                ).grid(row=numero, column=col, sticky="ew", ipadx=8, pady=1)
        if total is not None:
            ctk.CTkLabel(
                panel,
                text=f"Total:  {_pesos(total)}",
                font=("Segoe UI", 17, "bold"),
                text_color=COLOR_VERDE,
            ).grid(row=len(renglones) + 2, column=0, columnspan=2, sticky="e", pady=(4, 0))

    def _cargar_resumen_corte(self, resumen):
        for hijo in self.frame_resumen_corte.winfo_children():
            hijo.destroy()
        if resumen is None:
            ctk.CTkLabel(
                self.frame_resumen_corte,
                text="No hay un turno abierto.\nUsa «Abrir Turno» para comenzar.",
                font=("Segoe UI", 17, "bold"),
                text_color=COLOR_TEXTO_SECUNDARIO,
            ).grid(row=0, column=0, columnspan=2, pady=60)
            return

        fondo = resumen["turno"]["fondo_inicial"]
        entradas = resumen["total_entradas"]
        salidas = resumen["total_salidas"]

        def motivos(tipo):
            return [
                (m["motivo"] or f"{tipo.capitalize()} sin motivo", _pesos(m["monto"]))
                for m in resumen["movimientos"]
                if m["tipo"] == tipo
            ]

        self._panel_corte(
            0,
            0,
            "Entradas de Efectivo",
            [("Dinero inicial en caja", _pesos(fondo)), *motivos("entrada")],
            fondo + entradas,
        )
        self._panel_corte(
            0,
            1,
            "Dinero en Caja",
            [
                ("Fondo inicial", _pesos(fondo)),
                ("Ventas en efectivo  (+)", _pesos(resumen["total_ventas"])),
                ("Entradas  (+)", _pesos(entradas)),
                ("Salidas  (-)", _pesos(salidas)),
            ],
            resumen["efectivo_esperado"],
        )
        self._panel_corte(
            1,
            0,
            "Salidas y Pagos",
            motivos("salida"),
            salidas,
            "Sin salidas en este turno.",
        )
        productos = utilidad_por_producto(turno_id=resumen["turno"]["id"])
        productos.sort(key=lambda p: p["cantidad"], reverse=True)
        self._panel_corte(
            1,
            1,
            "Productos más vendidos",
            [(f"{p['nombre']}  × {p['cantidad']}", _pesos(p["ingreso"])) for p in productos[:5]],
            vacio="Aún no hay ventas en este turno.",
        )

    def cargar_pantalla_corte(self):
        self.tabla_corte.delete(*self.tabla_corte.get_children())

        resumen = resumen_turno_actual()
        hoy = date.today()
        self.lbl_titulo_corte.configure(
            text=f"CORTE DEL DÍA {hoy.day:02d} DE {_MESES[hoy.month - 1]} {hoy.year}"
        )
        if resumen is None:
            ventas = cargar_ventas()
            total, promedio, tickets = Decimal("0.00"), Decimal("0.00"), 0
            ganancia = Decimal("0.00")
            alcance = "Todo el historial (sin turno abierto)"
            texto_boton, tipo = "Abrir Turno", "primario"
        else:
            ventas = resumen["ventas"]
            total = resumen["total_ventas"]
            promedio = resumen["ticket_promedio"]
            tickets = resumen["num_tickets"]
            ganancia = resumen_utilidad(turno_id=resumen["turno"]["id"])["utilidad_bruta"]
            alcance = f"Turno abierto desde {resumen['turno']['fecha_apertura']}"
            texto_boton, tipo = "Hacer corte", "exito"

        self.btn_generar_corte.configure(text=texto_boton)
        self.btn_generar_corte.cambiar_tipo(tipo)
        self.lbl_alcance_tickets.configure(text=alcance)

        # De la más reciente a la más antigua.
        for venta in reversed(ventas):
            piezas = sum(item["cantidad"] for item in venta["productos"])
            self.tabla_corte.insert(
                "",
                "end",
                values=(
                    f"#{venta['id_venta']}",
                    venta["fecha"],
                    f"{piezas} pzs",
                    _pesos(venta["total"]),
                    _pesos(venta["efectivo"]),
                    _pesos(venta["cambio"]),
                ),
            )

        self.lbl_kpi_total_ventas.configure(text=_pesos(total))
        self.lbl_kpi_ganancia.configure(text=_pesos(ganancia))
        self.lbl_kpi_num_ventas.configure(text=str(tickets))
        self.lbl_kpi_ticket_prom.configure(text=_pesos(promedio))
        self._cargar_resumen_corte(resumen)

    def imprimir_corte(self):
        resumen = resumen_turno_actual()
        if resumen is None:
            messagebox.showwarning(
                "Turno cerrado",
                "No hay turno abierto. El corte se puede imprimir al momento de cerrarlo.",
            )
            return
        self._guardar_e_imprimir_corte(formatear_corte(resumen))

    def _guardar_e_imprimir_corte(self, texto):
        try:
            ruta = guardar_reporte(texto, "corte")
        except OSError as error:
            messagebox.showerror("Error al guardar", str(error))
            return
        ofrecer_impresion(ruta)

    # ------------------------------------------------------------------
    # Turnos y movimientos de efectivo
    # ------------------------------------------------------------------
    def realizar_corte_caja(self):
        if obtener_turno_actual() is None:
            self.modal_abrir_turno()
        else:
            self.modal_cerrar_turno()

    def modal_abrir_turno(self):
        ventana = self._crear_modal("Abrir Turno de Caja", 420, 310)
        ctk.CTkLabel(
            ventana,
            text="Apertura de Turno",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))
        ent_fondo = self._crear_campo(ventana, "Fondo inicial en caja ($):", "0.00")
        ent_notas = self._crear_campo(ventana, "Notas (opcional):", "")

        def confirmar(event=None):
            try:
                fondo = _leer_importe(ent_fondo.get().strip() or "0")
                abrir_turno(fondo, notas=ent_notas.get().strip())
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)
                return
            ventana.destroy()
            self.cargar_pantalla_corte()
            messagebox.showinfo("Turno abierto", f"Turno iniciado con fondo de {_pesos(fondo)}.")

        Boton(ventana, "Abrir Turno", confirmar, "guardar", "primario", height=40).pack(
            fill="x", padx=20, pady=(6, 0)
        )
        ent_fondo.focus_set()
        ventana.bind("<Return>", confirmar)

    def modal_movimiento_caja(self):
        if obtener_turno_actual() is None:
            messagebox.showwarning(
                "Turno cerrado",
                "Abre un turno de caja antes de registrar entradas o salidas de efectivo.",
            )
            return

        ventana = self._crear_modal("Movimiento de Efectivo", 430, 350)
        ctk.CTkLabel(
            ventana,
            text="Entrada / Salida de Efectivo",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))

        tipo_var = ctk.StringVar(value="entrada")
        ctk.CTkSegmentedButton(
            ventana,
            values=["entrada", "salida"],
            variable=tipo_var,
            height=36,
            corner_radius=6,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_PANEL_SECUNDARIO,
            selected_color=COLOR_TICKET_HEADER_AZUL,
            selected_hover_color=COLOR_ACCION_HOVER,
            unselected_color=COLOR_PANEL_SECUNDARIO,
            unselected_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
        ).pack(fill="x", padx=20, pady=(0, 12))

        ent_monto = self._crear_campo(ventana, "Monto ($):", "0.00")
        ent_motivo = self._crear_campo(
            ventana, "Motivo (opcional):", "Ej. Cambio extra / Pago a proveedor"
        )

        def confirmar(event=None):
            tipo = tipo_var.get()
            try:
                monto = _leer_importe(ent_monto.get().strip())
                resumen = resumen_turno_actual()
                if (
                    tipo == "salida"
                    and resumen is not None
                    and monto > resumen["efectivo_esperado"]
                    and not messagebox.askyesno(
                        "Salida mayor al efectivo",
                        f"En caja debería haber {_pesos(resumen['efectivo_esperado'])} "
                        f"y vas a sacar {_pesos(monto)}.\n\n¿Registrar de todos modos?",
                        parent=ventana,
                    )
                ):
                    return
                registrar_movimiento_caja(tipo, monto, motivo=ent_motivo.get().strip())
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)
                return
            ventana.destroy()
            self.cargar_pantalla_corte()
            messagebox.showinfo(
                "Movimiento registrado",
                f"{tipo.capitalize()} de {_pesos(monto)} registrada en el turno actual.",
            )

        Boton(ventana, "Guardar Movimiento", confirmar, "guardar", "primario", height=40).pack(
            fill="x", padx=20, pady=(6, 0)
        )
        ent_monto.focus_set()
        ventana.bind("<Return>", confirmar)

    def modal_cerrar_turno(self):
        resumen = resumen_turno_actual()
        if resumen is None:
            return

        ventana = self._crear_modal("Corte de Caja", 460, 480)
        ctk.CTkLabel(
            ventana,
            text="Arqueo y Cierre de Turno",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 8))

        info = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=8)
        info.pack(fill="x", padx=20, pady=(0, 12))
        renglones = [
            (f"Fondo inicial: {_pesos(resumen['turno']['fondo_inicial'])}", COLOR_TEXTO),
            (
                f"Ventas del turno ({resumen['num_tickets']} tickets): "
                f"{_pesos(resumen['total_ventas'])}",
                COLOR_TEXTO,
            ),
            (f"Entradas de efectivo: +{_pesos(resumen['total_entradas'])}", COLOR_AZUL),
            (f"Salidas de efectivo: -{_pesos(resumen['total_salidas'])}", COLOR_ROJO),
        ]
        for texto, color in renglones:
            ctk.CTkLabel(info, text=texto, font=("Segoe UI", 13), text_color=color).pack(
                anchor="w", padx=14, pady=1
            )
        ctk.CTkLabel(
            info,
            text=f"Efectivo esperado: {_pesos(resumen['efectivo_esperado'])}",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_VERDE,
        ).pack(anchor="w", padx=14, pady=(4, 8))

        ent_contado = self._crear_campo(ventana, "Efectivo contado en caja ($):", "0.00")
        ent_notas = self._crear_campo(ventana, "Observaciones (opcional):", "")

        def confirmar(event=None):
            try:
                contado = _leer_importe(ent_contado.get().strip())
                if not messagebox.askyesno(
                    "Confirmar corte",
                    f"¿Cerrar el turno con {_pesos(contado)} contados?\n\n"
                    "Esta acción no se puede deshacer.",
                    parent=ventana,
                ):
                    return
                resumen_final = resumen_turno_actual()
                cierre = cerrar_turno(contado, notas=ent_notas.get().strip())
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)
                return
            dif = cierre["diferencia"]
            estado = "Cuadrado" if dif == 0 else ("Sobrante" if dif > 0 else "Faltante")
            ventana.destroy()
            self.cargar_pantalla_corte()
            messagebox.showinfo(
                "Corte registrado",
                f"Esperado: {_pesos(cierre['efectivo_esperado'])}\n"
                f"Contado: {_pesos(cierre['efectivo_contado'])}\n"
                f"Diferencia ({estado}): {_pesos(dif)}",
            )
            self._guardar_e_imprimir_corte(formatear_corte(resumen_final, contado=contado))

        Boton(ventana, "Confirmar Corte de Caja", confirmar, "guardar", "exito", height=42).pack(
            fill="x", padx=20, pady=(6, 0)
        )
        ent_contado.focus_set()
        ventana.bind("<Return>", confirmar)

    def modal_historial_cortes(self):
        cortes = listar_cortes(limite=50)
        if not cortes:
            messagebox.showinfo("Historial de Cortes", "Aún no hay turnos cerrados.")
            return

        ventana = self._crear_modal("Historial de Cortes de Caja", 1100, 480)
        ctk.CTkLabel(
            ventana,
            text="Últimos cortes de caja",
            font=("Segoe UI", 20, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))

        tabla = self._crear_tabla_modal(
            ventana,
            [
                ("id", "TURNO", 90, "center", False),
                ("apertura", "APERTURA", 170, "center", True),
                ("cierre", "CIERRE", 170, "center", True),
                ("tickets", "TICKETS", 100, "center", False),
                ("ventas", "VENTAS", 120, "e", False),
                ("esperado", "ESPERADO", 120, "e", False),
                ("contado", "CONTADO", 120, "e", False),
                ("diferencia", "DIFERENCIA", 120, "e", False),
            ],
        )
        tabla.tag_configure("sobrante", foreground=COLOR_VERDE)
        tabla.tag_configure("faltante", foreground=COLOR_ROJO)

        for corte in cortes:
            dif = corte["diferencia"]
            etiquetas = ("sobrante",) if dif > 0 else ("faltante",) if dif < 0 else ()
            tabla.insert(
                "",
                "end",
                values=(
                    f"#{corte['id']}",
                    corte["fecha_apertura"],
                    corte["fecha_cierre"] or "—",
                    corte["num_tickets"],
                    _pesos(corte["total_ventas"]),
                    _pesos(corte["efectivo_esperado"]),
                    _pesos(corte["efectivo_contado"]),
                    _pesos(dif),
                ),
                tags=etiquetas,
            )

    # ------------------------------------------------------------------
    # Tickets
    # ------------------------------------------------------------------
    def modal_cancelar_venta(self):
        folio = self._ticket_seleccionado("cancelarlo")
        if folio is None:
            return
        venta = self._buscar_venta(folio)
        if venta is None:
            return

        ventana = self._crear_modal(f"Cancelar Ticket #{folio}", 430, 270)
        ctk.CTkLabel(
            ventana,
            text=f"Cancelar Ticket #{folio}",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_ROJO,
        ).pack(anchor="w", padx=20, pady=(18, 6))
        ctk.CTkLabel(
            ventana,
            text=f"Total: {_pesos(venta['total'])}. Se devolverá el stock al inventario.",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(anchor="w", padx=20, pady=(0, 12))
        ent_motivo = self._crear_campo(
            ventana, "Motivo de cancelación (opcional):", "Ej. Error de cobro / Devolución"
        )

        def confirmar(event=None):
            try:
                cancelar_venta(folio, motivo=ent_motivo.get().strip())
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)
                return
            ventana.destroy()
            self.cargar_pantalla_corte()
            self._refrescar_inventario()
            messagebox.showinfo(
                "Venta cancelada", f"El ticket #{folio} fue cancelado y su stock fue restaurado."
            )

        Boton(ventana, "Confirmar Cancelación", confirmar, "cancelar", "peligro", height=40).pack(
            fill="x", padx=20, pady=(6, 0)
        )
        ent_motivo.focus_set()
        ventana.bind("<Return>", confirmar)

    def _refrescar_inventario(self):
        """Actualiza las otras pantallas que muestran existencias, si están disponibles."""
        if hasattr(self, "cargar_pantalla_inventario"):
            buscador = getattr(self, "ent_buscar_ctrl_inv", None)
            self.cargar_pantalla_inventario(buscador.get().strip() if buscador else "")
        if hasattr(self, "cargar_tabla_inventario"):
            self.cargar_tabla_inventario()

    def reimprimir_ticket_seleccionado(self):
        folio = self._ticket_seleccionado("reimprimirlo")
        if folio is None:
            return
        venta = self._buscar_venta(folio)
        if venta is None:
            return
        self.generar_ticket_impresion(
            venta["id_venta"],
            venta["fecha"],
            venta["productos"],
            venta["total"],
            venta["efectivo"],
            venta["cambio"],
        )

    # ------------------------------------------------------------------
    # Reporte de utilidad
    # ------------------------------------------------------------------
    def modal_reporte_utilidad(self):
        ventana = self._crear_modal("Reporte de Utilidad y Rentabilidad", 960, 560)

        encabezado = ctk.CTkFrame(ventana, fg_color="transparent")
        encabezado.pack(fill="x", padx=20, pady=(18, 10))
        ctk.CTkLabel(
            encabezado,
            text="Reporte de Utilidad Bruta",
            font=("Segoe UI", 20, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(side="left")

        alcance_var = ctk.StringVar(value="Turno actual")
        selector = ctk.CTkSegmentedButton(
            encabezado,
            values=["Turno actual", "Todo el historial"],
            variable=alcance_var,
            height=34,
            corner_radius=6,
            font=("Segoe UI", 12, "bold"),
            fg_color=COLOR_PANEL_SECUNDARIO,
            selected_color=COLOR_TICKET_HEADER_AZUL,
            selected_hover_color=COLOR_ACCION_HOVER,
            unselected_color=COLOR_PANEL_SECUNDARIO,
            unselected_hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
        )
        selector.pack(side="right")

        marco_kpis = ctk.CTkFrame(ventana, fg_color="transparent")
        marco_kpis.pack(fill="x", padx=20, pady=(0, 12))
        marco_kpis.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="kpi")

        indicadores = [
            ("VENTAS NETAS", COLOR_AZUL),
            ("COSTO TOTAL", COLOR_ROJO),
            ("UTILIDAD BRUTA", COLOR_VERDE),
            ("MARGEN %", COLOR_NARANJA),
        ]
        lbl_ventas, lbl_costo, lbl_utilidad, lbl_margen = (
            self._crear_tarjeta_kpi(marco_kpis, i, titulo, color, tamano_valor=20)[1]
            for i, (titulo, color) in enumerate(indicadores)
        )

        tabla = self._crear_tabla_modal(
            ventana,
            [
                ("codigo", "CÓDIGO", 130, "center", False),
                ("nombre", "PRODUCTO", 220, "w", True),
                ("cantidad", "UNID.", 70, "center", False),
                ("ingreso", "INGRESO", 110, "e", False),
                ("costo", "COSTO", 110, "e", False),
                ("utilidad", "UTILIDAD", 110, "e", False),
                ("margen", "MARGEN", 90, "e", False),
            ],
        )

        def cargar_datos(_=None):
            tabla.delete(*tabla.get_children())

            turno_id = None
            if alcance_var.get() == "Turno actual":
                turno = obtener_turno_actual()
                if turno is None:
                    for etiqueta in (lbl_ventas, lbl_costo, lbl_utilidad):
                        etiqueta.configure(text="$0.00")
                    lbl_margen.configure(text="0.00%")
                    return
                turno_id = turno["id"]

            resumen = resumen_utilidad(turno_id=turno_id)
            lbl_ventas.configure(text=_pesos(resumen["ventas_netas"]))
            lbl_costo.configure(text=_pesos(resumen["costo_total"]))
            lbl_utilidad.configure(text=_pesos(resumen["utilidad_bruta"]))
            lbl_margen.configure(text=f"{resumen['margen_pct']:.2f}%")

            for item in utilidad_por_producto(turno_id=turno_id):
                tabla.insert(
                    "",
                    "end",
                    values=(
                        item["codigo"],
                        item["nombre"],
                        item["cantidad"],
                        _pesos(item["ingreso"]),
                        _pesos(item["costo"]),
                        _pesos(item["utilidad"]),
                        f"{item['margen_pct']:.2f}%",
                    ),
                )

        selector.configure(command=cargar_datos)
        cargar_datos()
