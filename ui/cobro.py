"""Ventana de cobro (F12): total, efectivo recibido y cambio."""

from decimal import Decimal, InvalidOperation

import customtkinter as ctk

from ui.tema import (
    COLOR_AZUL,
    COLOR_BORDE,
    COLOR_PANEL,
    COLOR_PANEL_SECUNDARIO,
    COLOR_TEXTO,
    COLOR_VERDE,
)

COLOR_ROJO = "#C0392B"
FUENTE = "Segoe UI"


def leer_monto(texto):
    """Convierte '$1,200.50' en Decimal. Devuelve None si no es un monto válido."""
    try:
        monto = Decimal(texto.replace("$", "").replace(",", "").strip())
    except InvalidOperation:
        return None
    if not monto.is_finite() or monto < 0:
        return None
    return monto


class VentanaCobro(ctk.CTkToplevel):
    """al_confirmar(pago, imprimir) debe registrar la venta y devolver True si se guardó."""

    def __init__(self, master, total, articulos, al_confirmar):
        super().__init__(master)
        self.withdraw()  # se muestra ya medida y centrada
        self.title("Venta de productos: Cobrar")
        self.configure(fg_color=COLOR_PANEL)
        self.resizable(False, False)
        self.transient(master)

        self.total = Decimal(total)
        self.al_confirmar = al_confirmar
        self._procesando = False

        self._crear_contenido(articulos)
        self._crear_atajos()
        self._actualizar_cambio()
        self._mostrar(master)

    def _crear_contenido(self, articulos):
        self.grid_columnconfigure(0, weight=1)

        izquierda = ctk.CTkFrame(self, fg_color="transparent")
        izquierda.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)
        izquierda.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            izquierda,
            text="COBRAR",
            anchor="w",
            fg_color=COLOR_AZUL,
            text_color="#FFFFFF",
            corner_radius=4,
            height=38,
            font=(FUENTE, 20, "bold"),
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            izquierda, text="Total a cobrar", text_color=COLOR_TEXTO, font=(FUENTE, 20)
        ).grid(row=1, column=0, pady=(14, 0))
        ctk.CTkLabel(
            izquierda,
            text=f"${self.total:,.2f}",
            text_color=COLOR_AZUL,
            font=(FUENTE, 64, "bold"),
        ).grid(row=2, column=0, pady=(0, 24))

        pago = ctk.CTkFrame(izquierda, fg_color="transparent")
        pago.grid(row=3, column=0, pady=(0, 24))
        for fila, texto in enumerate(("Pagó con:", "Su cambio:")):
            ctk.CTkLabel(pago, text=texto, text_color=COLOR_TEXTO, font=(FUENTE, 20)).grid(
                row=fila, column=0, sticky="e", padx=(0, 12), pady=6
            )

        self.entrada_pago = ctk.CTkEntry(
            pago,
            width=220,
            height=46,
            text_color=COLOR_VERDE,
            border_color=COLOR_BORDE,
            font=(FUENTE, 26, "bold"),
        )
        self.entrada_pago.grid(row=0, column=1, sticky="w")
        self.entrada_pago.insert(0, f"{self.total:.2f}")
        self.entrada_pago.bind("<KeyRelease>", lambda e: self._actualizar_cambio())

        self.lbl_cambio = ctk.CTkLabel(pago, text="", font=(FUENTE, 28, "bold"))
        self.lbl_cambio.grid(row=1, column=1, sticky="w")

        derecha = ctk.CTkFrame(self, fg_color=COLOR_PANEL_SECUNDARIO, corner_radius=8)
        derecha.grid(row=0, column=1, sticky="ns", padx=(8, 16), pady=16)

        self.btn_imprimir = self._boton(
            derecha, "F1 - Cobrar e imprimir ticket", lambda: self._confirmar(True)
        )
        self.btn_registrar = self._boton(
            derecha, "F2 / Enter - Cobrar sin imprimir", lambda: self._confirmar(False)
        )
        self._boton(derecha, "Esc - Cancelar", self.destroy, COLOR_ROJO)

        ctk.CTkLabel(
            derecha,
            text="Total de artículos:",
            text_color=COLOR_TEXTO,
            font=(FUENTE, 15, "bold"),
        ).pack(pady=(24, 0))
        ctk.CTkLabel(
            derecha, text=str(articulos), text_color=COLOR_AZUL, font=(FUENTE, 24, "bold")
        ).pack(pady=(0, 12))

    def _boton(self, padre, texto, comando, color_texto=COLOR_TEXTO):
        boton = ctk.CTkButton(
            padre,
            text=texto,
            command=comando,
            width=270,
            height=52,
            fg_color="#FFFFFF",
            hover_color="#CFE0F7",
            border_width=2,
            border_color="#4A6285",
            text_color=color_texto,
            font=(FUENTE, 14, "bold"),
        )
        boton.pack(padx=12, pady=(12, 0))
        return boton

    def _crear_atajos(self):
        self.bind("<F1>", lambda e: self._confirmar(True))
        self.bind("<F2>", lambda e: self._confirmar(False))
        self.bind("<Return>", lambda e: self._confirmar(False))
        self.bind("<KP_Enter>", lambda e: self._confirmar(False))
        self.bind("<Escape>", lambda e: self.destroy())

    def _actualizar_cambio(self):
        pago = leer_monto(self.entrada_pago.get())
        valido = pago is not None and pago >= self.total
        if pago is None:
            self.lbl_cambio.configure(text="Monto no válido", text_color=COLOR_ROJO)
        elif valido:
            self.lbl_cambio.configure(text=f"${pago - self.total:,.2f}", text_color=COLOR_VERDE)
        else:
            self.lbl_cambio.configure(
                text=f"Faltan ${self.total - pago:,.2f}", text_color=COLOR_ROJO
            )
        estado = "normal" if valido else "disabled"
        self.btn_imprimir.configure(state=estado)
        self.btn_registrar.configure(state=estado)

    def _confirmar(self, imprimir):
        pago = leer_monto(self.entrada_pago.get())
        if self._procesando or pago is None or pago < self.total:
            return "break"
        self._procesando = True  # evita registrar la venta dos veces
        guardada = False
        try:
            guardada = self.al_confirmar(pago, imprimir)
        finally:
            if not guardada:
                self._procesando = False
        if guardada:
            self.destroy()
        return "break"

    def _mostrar(self, master):
        self.update_idletasks()
        ancho_px, alto_px = self.winfo_reqwidth(), self.winfo_reqheight()
        escala = ctk.ScalingTracker.get_window_scaling(self)
        x = master.winfo_rootx() + max(0, (master.winfo_width() - ancho_px) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - alto_px) // 2)
        # CustomTkinter escala el ancho y alto, pero no la posición
        self.geometry(f"{round(ancho_px / escala)}x{round(alto_px / escala)}+{x}+{y}")
        self.deiconify()
        self.after(150, self._enfocar)

    def _enfocar(self):
        self.lift()
        self.grab_set()
        self.entrada_pago.focus_force()
        self.entrada_pago.select_range(0, "end")
