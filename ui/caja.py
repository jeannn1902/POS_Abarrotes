"""Módulo de interfaz para [F4] Corte de Caja, turnos, movimientos e historial."""

from decimal import Decimal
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
from core.errores import NoHayTurnoAbierto
from core.ventas import cancelar_venta, cargar_ventas
from ui.tema import (
    COLOR_ACCION_HOVER,
    COLOR_ACCION_SECUNDARIA,
    COLOR_AZUL,
    COLOR_AZUL_HOVER,
    COLOR_BORDE,
    COLOR_BORDE_SUAVE,
    COLOR_FONDO,
    COLOR_NARANJA,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_ROJO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_VERDE,
    COLOR_VERDE_HOVER,
)


class CajaMixin:
    """Agrupa la vista y los modales de turnos, movimientos y corte de caja."""

    def crear_modulo_corte(self):
        self.frame_corte_modulo = ctk.CTkFrame(self.contenedor_modulos, fg_color="transparent")
        self.frame_corte_modulo.grid_columnconfigure(0, weight=1)
        self.frame_corte_modulo.grid_rowconfigure(1, weight=1)

        self.frame_kpis_corte = ctk.CTkFrame(self.frame_corte_modulo, fg_color="transparent")
        self.frame_kpis_corte.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.frame_kpis_corte.grid_columnconfigure((0, 1, 2), weight=1)

        def crear_tarjeta_corte(padre, col, titulo, color_valor):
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
                text="$0.00",
                font=("Segoe UI", 27, "bold"),
                text_color=color_valor,
            )
            lbl_val.pack(pady=(0, 14))
            return lbl_val

        self.lbl_kpi_total_ventas = crear_tarjeta_corte(
            self.frame_kpis_corte, 0, "TOTAL VENDIDO EN TURNO", COLOR_VERDE
        )
        self.lbl_kpi_num_ventas = crear_tarjeta_corte(
            self.frame_kpis_corte, 1, "TICKETS COBRADOS", COLOR_AZUL
        )
        self.lbl_kpi_ticket_prom = crear_tarjeta_corte(
            self.frame_kpis_corte, 2, "TICKET PROMEDIO", COLOR_NARANJA
        )

        self.frame_panel_corte = ctk.CTkFrame(
            self.frame_corte_modulo,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDE_SUAVE,
        )
        self.frame_panel_corte.grid(row=1, column=0, sticky="nsew")
        self.frame_panel_corte.grid_rowconfigure(1, weight=1)
        self.frame_panel_corte.grid_columnconfigure(0, weight=1)

        self.frame_top_corte = ctk.CTkFrame(self.frame_panel_corte, fg_color="transparent")
        self.frame_top_corte.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        self.frame_top_corte.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.frame_top_corte,
            text="Historial de Ventas Registradas",
            font=("Segoe UI", 16, "bold"),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=0, sticky="w")
        self.btn_mov_efectivo = ctk.CTkButton(
            self.frame_top_corte,
            text="Mov. Efectivo",
            command=self.modal_movimiento_caja,
            height=40,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_ACCION_SECUNDARIA,
            hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            border_width=1,
            border_color=COLOR_BORDE,
        )
        self.btn_mov_efectivo.grid(row=0, column=1, sticky="e", padx=(0, 10))
        self.btn_cancelar_venta = ctk.CTkButton(
            self.frame_top_corte,
            text="Cancelar Ticket",
            command=self.modal_cancelar_venta,
            height=40,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_ROJO,
            hover_color="#A5313C",
            text_color="#FFFFFF",
        )
        self.btn_cancelar_venta.grid(row=0, column=2, sticky="e", padx=(0, 10))
        self.btn_historial_cortes = ctk.CTkButton(
            self.frame_top_corte,
            text="Historial de Cortes",
            command=self.modal_historial_cortes,
            height=40,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_ACCION_SECUNDARIA,
            hover_color=COLOR_ACCION_HOVER,
            text_color=COLOR_TEXTO,
            border_width=1,
            border_color=COLOR_BORDE,
        )
        self.btn_historial_cortes.grid(row=0, column=3, sticky="e", padx=(0, 10))
        self.btn_generar_corte = ctk.CTkButton(
            self.frame_top_corte,
            text="Realizar Arqueo / Corte de Caja",
            command=self.realizar_corte_caja,
            height=40,
            corner_radius=10,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_VERDE,
            hover_color=COLOR_VERDE_HOVER,
        )
        self.btn_generar_corte.grid(row=0, column=4, sticky="e")

        self.frame_tree_corte = ctk.CTkFrame(self.frame_panel_corte, fg_color="transparent")
        self.frame_tree_corte.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 15))
        self.frame_tree_corte.grid_columnconfigure(0, weight=1)
        self.frame_tree_corte.grid_rowconfigure(0, weight=1)

        cols_corte = ("id_venta", "fecha", "articulos", "total", "efectivo", "cambio")
        self.tabla_corte = ttk.Treeview(self.frame_tree_corte, columns=cols_corte, show="headings")

        encabezados = [
            ("id_venta", "TICKET #", 120),
            ("fecha", "FECHA Y HORA", 190),
            ("articulos", "ARTÍCULOS", 100),
            ("total", "TOTAL", 120),
            ("efectivo", "EFECTIVO", 120),
            ("cambio", "CAMBIO", 120),
        ]
        for col, texto, ancho in encabezados:
            self.tabla_corte.heading(col, text=texto)
            self.tabla_corte.column(col, width=ancho, anchor="center")

        scroll_corte = ttk.Scrollbar(
            self.frame_tree_corte, orient="vertical", command=self.tabla_corte.yview
        )
        self.tabla_corte.configure(yscrollcommand=scroll_corte.set)
        self.tabla_corte.grid(row=0, column=0, sticky="nsew")
        scroll_corte.grid(row=0, column=1, sticky="ns")

    def cargar_pantalla_corte(self):
        for fila in self.tabla_corte.get_children():
            self.tabla_corte.delete(fila)

        resumen = resumen_turno_actual()
        if resumen is None:
            ventas = cargar_ventas()
            self.btn_generar_corte.configure(
                text="Abrir Turno de Caja",
                fg_color=COLOR_AZUL,
                hover_color=COLOR_AZUL_HOVER,
            )
            total_acumulado = sum((parse_pesos(v.get("total", 0)) for v in ventas), Decimal("0.00"))
            num_tickets = len(ventas)
        else:
            ventas = resumen["ventas"]
            self.btn_generar_corte.configure(
                text="Realizar Arqueo / Corte de Caja",
                fg_color=COLOR_VERDE,
                hover_color=COLOR_VERDE_HOVER,
            )
            total_acumulado = resumen["total_ventas"]
            num_tickets = resumen["num_tickets"]

        for v in ventas:
            monto_total = parse_pesos(v.get("total", 0))
            monto_efectivo = parse_pesos(v.get("efectivo", 0))
            monto_cambio = parse_pesos(v.get("cambio", 0))
            lista_prods = v.get("productos", v.get("items", v.get("carrito", [])))
            num_items = sum(int(item.get("cantidad", 1)) for item in lista_prods)
            self.tabla_corte.insert(
                "",
                "0",
                values=(
                    f"#{v.get('id_venta', '---')}",
                    v.get("fecha", "N/A"),
                    f"{num_items} pzs",
                    f"${monto_total:.2f}",
                    f"${monto_efectivo:.2f}",
                    f"${monto_cambio:.2f}",
                ),
            )

        promedio = (total_acumulado / num_tickets) if num_tickets > 0 else Decimal("0.00")
        self.lbl_kpi_total_ventas.configure(text=f"${total_acumulado:.2f}")
        self.lbl_kpi_num_ventas.configure(text=str(num_tickets))
        self.lbl_kpi_ticket_prom.configure(text=f"${promedio:.2f}")

    def realizar_corte_caja(self):
        if obtener_turno_actual() is None:
            self.modal_abrir_turno()
        else:
            self.modal_cerrar_turno()

    def modal_abrir_turno(self):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Abrir Turno de Caja")
        ventana.geometry("420x280")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Apertura de Turno",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))
        ctk.CTkLabel(
            ventana,
            text="Fondo inicial en caja ($):",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20)
        ent_fondo = ctk.CTkEntry(ventana, placeholder_text="0.00", font=("Segoe UI", 14), height=38)
        ent_fondo.pack(fill="x", padx=20, pady=(4, 10))
        ent_notas = ctk.CTkEntry(
            ventana,
            placeholder_text="Notas (opcional)",
            font=("Segoe UI", 13),
            height=36,
        )
        ent_notas.pack(fill="x", padx=20, pady=(0, 14))

        def confirmar(event=None):
            try:
                fondo = parse_pesos(ent_fondo.get().strip() or 0)
                abrir_turno(fondo, notas=ent_notas.get().strip())
                ventana.destroy()
                self.cargar_pantalla_corte()
                messagebox.showinfo("Turno abierto", f"Turno iniciado con fondo de ${fondo:.2f}.")
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Abrir Turno",
            command=confirmar,
            height=40,
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
            font=("Segoe UI", 13, "bold"),
        ).pack(fill="x", padx=20)
        ent_fondo.focus_set()
        ventana.bind("<Return>", confirmar)

    def modal_movimiento_caja(self):
        if obtener_turno_actual() is None:
            messagebox.showwarning(
                "Turno cerrado",
                "Abre un turno de caja antes de registrar entradas o salidas de efectivo.",
            )
            return

        ventana = ctk.CTkToplevel(self)
        ventana.title("Movimiento de Efectivo")
        ventana.geometry("430x330")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Entrada / Salida de Efectivo",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))

        tipo_var = ctk.StringVar(value="entrada")
        selector_tipo = ctk.CTkSegmentedButton(
            ventana,
            values=["entrada", "salida"],
            variable=tipo_var,
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        selector_tipo.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(
            ventana,
            text="Monto ($):",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20)
        ent_monto = ctk.CTkEntry(
            ventana, placeholder_text="0.00", font=("Segoe UI", 14), height=38
        )
        ent_monto.pack(fill="x", padx=20, pady=(4, 10))

        ctk.CTkLabel(
            ventana,
            text="Motivo (opcional):",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20)
        ent_motivo = ctk.CTkEntry(
            ventana,
            placeholder_text="Ej. Cambio extra / Pago a proveedor",
            font=("Segoe UI", 13),
            height=36,
        )
        ent_motivo.pack(fill="x", padx=20, pady=(4, 16))

        def confirmar(event=None):
            tipo = tipo_var.get()
            motivo = ent_motivo.get().strip()
            try:
                monto = parse_pesos(ent_monto.get().strip())
                registrar_movimiento_caja(tipo, monto, motivo=motivo)
                ventana.destroy()
                self.cargar_pantalla_corte()
                etiqueta = "Entrada" if tipo == "entrada" else "Salida"
                messagebox.showinfo(
                    "Movimiento registrado",
                    f"{etiqueta} de ${monto:.2f} registrada en el turno actual.",
                )
            except (ValueError, NoHayTurnoAbierto) as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Guardar Movimiento",
            command=confirmar,
            height=40,
            fg_color=COLOR_AZUL,
            hover_color=COLOR_AZUL_HOVER,
            font=("Segoe UI", 13, "bold"),
        ).pack(fill="x", padx=20)
        ent_monto.focus_set()
        ventana.bind("<Return>", confirmar)
        ventana.bind("<Escape>", lambda e: ventana.destroy())

    def modal_cerrar_turno(self):
        resumen = resumen_turno_actual()
        if resumen is None:
            return

        turno = resumen["turno"]
        ventana = ctk.CTkToplevel(self)
        ventana.title("Corte de Caja")
        ventana.geometry("460x450")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Arqueo y Cierre de Turno",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 8))

        info = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=8)
        info.pack(fill="x", padx=20, pady=(0, 12))
        ctk.CTkLabel(
            info,
            text=f"Fondo inicial: ${turno['fondo_inicial']:.2f}",
            font=("Segoe UI", 13),
        ).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            info,
            text=(
                f"Ventas del turno ({resumen['num_tickets']} tickets): "
                f"${resumen['total_ventas']:.2f}"
            ),
            font=("Segoe UI", 13),
        ).pack(anchor="w", padx=14, pady=2)
        ctk.CTkLabel(
            info,
            text=f"Entradas de efectivo: +${resumen['total_entradas']:.2f}",
            font=("Segoe UI", 13),
            text_color=COLOR_AZUL,
        ).pack(anchor="w", padx=14, pady=2)
        ctk.CTkLabel(
            info,
            text=f"Salidas de efectivo: -${resumen['total_salidas']:.2f}",
            font=("Segoe UI", 13),
            text_color=COLOR_ROJO,
        ).pack(anchor="w", padx=14, pady=2)
        ctk.CTkLabel(
            info,
            text=f"Efectivo esperado: ${resumen['efectivo_esperado']:.2f}",
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_VERDE,
        ).pack(anchor="w", padx=14, pady=(4, 10))

        ctk.CTkLabel(
            ventana,
            text="Efectivo contado en caja ($):",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20)
        ent_contado = ctk.CTkEntry(
            ventana, placeholder_text="0.00", font=("Segoe UI", 15), height=40
        )
        ent_contado.pack(fill="x", padx=20, pady=(4, 10))
        ent_notas = ctk.CTkEntry(
            ventana,
            placeholder_text="Observaciones (opcional)",
            font=("Segoe UI", 13),
            height=36,
        )
        ent_notas.pack(fill="x", padx=20, pady=(0, 14))

        def confirmar(event=None):
            try:
                contado = parse_pesos(ent_contado.get().strip())
                cierre = cerrar_turno(contado, notas=ent_notas.get().strip())
                dif = cierre["diferencia"]
                estado_dif = "Cuadrado" if dif == 0 else ("Sobrante" if dif > 0 else "Faltante")
                ventana.destroy()
                self.cargar_pantalla_corte()
                messagebox.showinfo(
                    "Corte registrado",
                    f"Esperado: ${cierre['efectivo_esperado']:.2f}\n"
                    f"Contado:  ${cierre['efectivo_contado']:.2f}\n"
                    f"Diferencia ({estado_dif}): ${dif:.2f}",
                )
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Confirmar Corte de Caja",
            command=confirmar,
            height=42,
            fg_color=COLOR_VERDE,
            hover_color=COLOR_VERDE_HOVER,
            font=("Segoe UI", 13, "bold"),
        ).pack(fill="x", padx=20)
        ent_contado.focus_set()
        ventana.bind("<Return>", confirmar)

    def modal_historial_cortes(self):
        cortes = listar_cortes(limite=50)
        if not cortes:
            messagebox.showinfo("Historial de Cortes", "Aún no hay turnos cerrados.")
            return

        ventana = ctk.CTkToplevel(self)
        ventana.title("Historial de Cortes de Caja")
        ventana.geometry("980x480")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text="Últimos cortes de caja",
            font=("Segoe UI", 20, "bold"),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", padx=20, pady=(18, 10))

        frame_tabla = ctk.CTkFrame(ventana, fg_color=COLOR_PANEL, corner_radius=12)
        frame_tabla.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        frame_tabla.grid_columnconfigure(0, weight=1)
        frame_tabla.grid_rowconfigure(0, weight=1)

        columnas = (
            "id",
            "apertura",
            "cierre",
            "tickets",
            "ventas",
            "esperado",
            "contado",
            "diferencia",
        )
        tabla = ttk.Treeview(frame_tabla, columns=columnas, show="headings")
        encabezados = [
            ("id", "TURNO", 75, "center"),
            ("apertura", "APERTURA", 150, "center"),
            ("cierre", "CIERRE", 150, "center"),
            ("tickets", "TICKETS", 80, "center"),
            ("ventas", "VENTAS", 110, "e"),
            ("esperado", "ESPERADO", 110, "e"),
            ("contado", "CONTADO", 110, "e"),
            ("diferencia", "DIFERENCIA", 115, "e"),
        ]
        for col, texto, ancho, ancla in encabezados:
            tabla.heading(col, text=texto, anchor=ancla)
            tabla.column(
                col,
                width=ancho,
                minwidth=70,
                anchor=ancla,
                stretch=(col in ("apertura", "cierre")),
            )

        tabla.tag_configure("sobrante", foreground=COLOR_VERDE)
        tabla.tag_configure("faltante", foreground=COLOR_ROJO)

        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        tabla.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scroll.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=10)

        for c in cortes:
            dif = c["diferencia"]
            if dif > 0:
                etiqueta = ("sobrante",)
            elif dif < 0:
                etiqueta = ("faltante",)
            else:
                etiqueta = ()

            tabla.insert(
                "",
                "end",
                values=(
                    f"#{c['id']}",
                    c["fecha_apertura"],
                    c["fecha_cierre"] or "—",
                    c["num_tickets"],
                    f"${c['total_ventas']:.2f}",
                    f"${c['efectivo_esperado']:.2f}",
                    f"${c['efectivo_contado']:.2f}",
                    f"${dif:.2f}",
                ),
                tags=etiqueta,
            )

        ventana.bind("<Escape>", lambda e: ventana.destroy())

    def modal_cancelar_venta(self):
        seleccion = self.tabla_corte.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selección requerida",
                "Selecciona un ticket de la tabla para cancelarlo.",
            )
            return

        valores = self.tabla_corte.item(seleccion[0])["values"]
        folio = str(valores[0]).lstrip("#").strip()
        total_txt = str(valores[3])

        ventana = ctk.CTkToplevel(self)
        ventana.title(f"Cancelar Ticket #{folio}")
        ventana.geometry("430x270")
        ventana.configure(fg_color=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        ctk.CTkLabel(
            ventana,
            text=f"Cancelar Ticket #{folio}",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_ROJO,
        ).pack(anchor="w", padx=20, pady=(18, 6))
        ctk.CTkLabel(
            ventana,
            text=f"Total: {total_txt} — Se devolverá el stock al inventario.",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkLabel(
            ventana,
            text="Motivo de cancelación (opcional):",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20)
        ent_motivo = ctk.CTkEntry(
            ventana,
            placeholder_text="Ej. Error de cobro / Cliente devolvió",
            font=("Segoe UI", 13),
            height=38,
        )
        ent_motivo.pack(fill="x", padx=20, pady=(4, 16))

        def confirmar(event=None):
            motivo = ent_motivo.get().strip()
            try:
                cancelar_venta(folio, motivo=motivo)
                ventana.destroy()
                self.cargar_pantalla_corte()
                if hasattr(self, "cargar_pantalla_inventario"):
                    filtro = (
                        self.ent_buscar_ctrl_inv.get().strip()
                        if hasattr(self, "ent_buscar_ctrl_inv")
                        else ""
                    )
                    self.cargar_pantalla_inventario(filtro)
                if hasattr(self, "cargar_tabla_inventario"):
                    self.cargar_tabla_inventario()
                messagebox.showinfo(
                    "Venta cancelada",
                    f"El ticket #{folio} fue cancelado y su stock fue restaurado.",
                )
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=ventana)

        ctk.CTkButton(
            ventana,
            text="Confirmar Cancelación",
            command=confirmar,
            height=40,
            fg_color=COLOR_ROJO,
            hover_color="#A5313C",
            font=("Segoe UI", 13, "bold"),
        ).pack(fill="x", padx=20)
        ent_motivo.focus_set()
        ventana.bind("<Return>", confirmar)
        ventana.bind("<Escape>", lambda e: ventana.destroy())
