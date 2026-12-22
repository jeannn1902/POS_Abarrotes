"""Ventana de búsqueda de productos [F10]."""

import unicodedata
from tkinter import messagebox, ttk

import customtkinter as ctk

from core.productos import eliminar_producto, obtener_todos_los_productos
from ui.botones import Boton
from ui.componentes import crear_banda
from ui.tema import (
    COLOR_AZUL,
    COLOR_CAMPO,
    COLOR_FONDO,
    COLOR_PANEL,
    COLOR_TEXTO_SECUNDARIO,
)


def _normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para que 'jamon' encuentre 'Jamón'."""
    descompuesto = unicodedata.normalize("NFD", str(texto).casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


class BusquedaMixin:
    def buscar_articulo_modal(self, event=None):
        v = ctk.CTkToplevel(self)
        v.title("Búsqueda de Productos")
        v.geometry("860x620")
        v.minsize(760, 480)
        v.configure(fg_color=COLOR_FONDO)
        v.transient(self)
        v.grab_set()
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(3, weight=1)

        banda, _ = crear_banda(v, "BÚSQUEDA")
        banda.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        ctk.CTkLabel(
            v,
            text="Escribe parte del nombre o del código. Usa ↑ y ↓ para moverte.",
            font=("Segoe UI", 13),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).grid(row=1, column=0)
        ent = ctk.CTkEntry(
            v,
            placeholder_text="🔍  Buscar producto...",
            font=("Segoe UI", 17),
            height=46,
            corner_radius=8,
            border_width=2,
            fg_color=COLOR_CAMPO,
            border_color=COLOR_AZUL,
        )
        ent.grid(row=2, column=0, sticky="ew", padx=12, pady=(2, 8))

        marco = ctk.CTkFrame(v, fg_color=COLOR_PANEL, corner_radius=8)
        marco.grid(row=3, column=0, sticky="nsew", padx=12)
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        columnas = [
            ("nombre", "DESCRIPCIÓN DEL PRODUCTO", 295, "w", True),
            ("precio", "PRECIO VENTA", 175, "e", False),
            ("stock", "EXISTENCIA", 130, "center", False),
            ("codigo", "CÓDIGO", 170, "w", False),
        ]
        tb = ttk.Treeview(
            marco, columns=[c[0] for c in columnas], show="headings", style="Buscar.Treeview"
        )
        for col, texto, ancho, ancla, estira in columnas:
            tb.heading(col, text=texto, anchor=ancla)
            tb.column(col, width=ancho, minwidth=80, anchor=ancla, stretch=estira)
        scroll = ttk.Scrollbar(marco, orient="vertical", command=tb.yview)
        tb.configure(yscrollcommand=scroll.set)
        tb.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        scroll.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)

        productos = obtener_todos_los_productos()

        def marcar(codigo):
            tb.selection_set(codigo)
            tb.focus(codigo)
            tb.see(codigo)

        def cargar():
            palabras = _normalizar(ent.get()).split()
            tb.delete(*tb.get_children())
            for p in productos:
                texto = _normalizar(f"{p['nombre']} {p['codigo']}")
                if all(palabra in texto for palabra in palabras):
                    tb.insert(
                        "",
                        "end",
                        iid=p["codigo"],
                        values=(p["nombre"], f"${p['precio_venta']:,.2f}", p["stock"], p["codigo"]),
                    )
            if tb.get_children():
                marcar(tb.get_children()[0])

        def seleccionado():
            if not tb.selection():
                messagebox.showwarning("Sin selección", "Selecciona un producto.", parent=v)
                return None
            return tb.selection()[0]

        def mover(paso):
            filas = tb.get_children()
            if filas:
                actual = filas.index(tb.selection()[0]) if tb.selection() else 0
                marcar(filas[max(0, min(len(filas) - 1, actual + paso))])
            return "break"

        def aceptar(event=None):
            codigo = seleccionado()
            if codigo is None:
                return
            v.destroy()
            self.entrada_codigo.delete(0, "end")
            self.entrada_codigo.insert(0, codigo)
            self.escaneo_codigo()

        def modificar():
            codigo = seleccionado()
            if codigo is not None:
                v.destroy()
                self.editar_producto(codigo)

        def eliminar():
            codigo = seleccionado()
            if codigo is None:
                return
            if any(item["codigo"] == codigo for item in self.lineas_ticket):
                messagebox.showwarning(
                    "En la venta actual",
                    "Quita el producto del ticket antes de eliminarlo.",
                    parent=v,
                )
                return
            nombre = tb.set(codigo, "nombre")
            if not messagebox.askyesno("Confirmar", f"¿Eliminar '{nombre}'?", parent=v):
                return
            try:
                eliminar_producto(codigo)
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=v)
                return
            productos[:] = obtener_todos_los_productos()
            cargar()

        editar = ctk.CTkFrame(v, fg_color="transparent")
        editar.grid(row=4, column=0, pady=8)
        Boton(editar, "Modificar Producto", modificar, "editar", width=190).pack(
            side="left", padx=6
        )
        Boton(editar, "Eliminar Producto", eliminar, "eliminar", width=190).pack(
            side="left", padx=6
        )
        pie = ctk.CTkFrame(v, fg_color="transparent")
        pie.grid(row=5, column=0, sticky="ew", padx=12, pady=(0, 12))
        Boton(pie, "ENTER - Aceptar", aceptar, "guardar", "exito", width=240, height=46).pack(
            side="left"
        )
        Boton(pie, "ESC - Cancelar", v.destroy, "cancelar", width=200, height=46).pack(side="right")

        def al_escribir(event):
            if event.keysym not in ("Up", "Down", "Return", "KP_Enter", "Escape"):
                cargar()

        ent.bind("<KeyRelease>", al_escribir)
        ent.bind("<Up>", lambda e: mover(-1))
        ent.bind("<Down>", lambda e: mover(1))
        tb.bind("<Double-1>", lambda e: aceptar() if tb.identify_row(e.y) else None)
        v.bind("<Return>", aceptar)
        v.bind("<Escape>", lambda e: v.destroy())
        cargar()
        # CustomTkinter tarda un poco en mostrar la ventana; se enfoca después.
        v.after(150, ent.focus_set)
