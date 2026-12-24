"""Ventana de búsqueda de productos [F10]."""

import unicodedata
from tkinter import messagebox, ttk

import customtkinter as ctk

from core.productos import eliminar_producto, obtener_todos_los_productos
from ui.botones import Boton
from ui.componentes import centrar_modal, crear_banda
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


def _formatear_stock(stock, a_granel: bool = False) -> str:
    """Quita ceros decimales innecesarios en productos por pieza."""
    valor = float(stock)
    if a_granel:
        return f"{valor:.3f}".rstrip("0").rstrip(".") or "0"
    if valor.is_integer():
        return str(int(valor))
    return f"{valor:.3f}".rstrip("0").rstrip(".")


def _indexar(lista: list[dict]) -> list[dict]:
    """Precalcula el texto normalizado para filtrar rápido al teclear."""
    for p in lista:
        p["_busqueda"] = _normalizar(f"{p['nombre']} {p['codigo']}")
    return lista


class BusquedaMixin:
    def buscar_articulo_modal(self, event=None):
        if hasattr(self, "_modal_busqueda") and self._modal_busqueda.winfo_exists():
            self._refrescar_busqueda()
            return

        v = ctk.CTkToplevel(self)
        self._modal_busqueda = v
        v.withdraw()  # se muestra ya armada, cargada y centrada
        v.title("Búsqueda de Productos")
        v.configure(fg_color=COLOR_FONDO)
        v.minsize(720, 440)
        v.transient(self)
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(3, weight=1)

        banda, _ = crear_banda(v, "BÚSQUEDA")
        banda.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 2))
        ctk.CTkLabel(
            v,
            text="Escribe parte del nombre o del código. Usa ↑ y ↓ para moverte.",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXTO_SECUNDARIO,
        ).grid(row=1, column=0)
        ent = ctk.CTkEntry(
            v,
            placeholder_text="🔍  Buscar producto...",
            font=("Segoe UI", 14),
            height=40,
            corner_radius=8,
            border_width=2,
            fg_color=COLOR_CAMPO,
            border_color=COLOR_AZUL,
        )
        ent.grid(row=2, column=0, sticky="ew", padx=12, pady=(2, 6))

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

        productos: list[dict] = []

        def cerrar(event=None):
            v.grab_release()
            v.withdraw()
            return "break"

        def marcar(codigo):
            tb.selection_set(codigo)
            tb.focus(codigo)
            tb.see(codigo)

        def cargar():
            palabras = _normalizar(ent.get()).split()
            tb.delete(*tb.get_children())
            insertados = 0
            limite = 50 if not palabras else None
            for p in productos:
                if all(palabra in p["_busqueda"] for palabra in palabras):
                    tb.insert(
                        "",
                        "end",
                        iid=p["codigo"],
                        values=(
                            p["nombre"],
                            f"${p['precio_venta']:,.2f}",
                            _formatear_stock(p["stock"], bool(p.get("a_granel", False))),
                            p["codigo"],
                        ),
                    )
                    insertados += 1
                    if limite is not None and insertados >= limite:
                        break
            if tb.get_children():
                marcar(tb.get_children()[0])

        def refrescar():
            productos[:] = _indexar(obtener_todos_los_productos())
            ent.delete(0, "end")
            cargar()
            centrar_modal(
                v,
                self,
                ancho_logico=820,
                alto_logico=590,
                ajuste_y=-28,
                al_enfocar=ent.focus_force,
                retraso_ms=20,
            )

        self._refrescar_busqueda = refrescar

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
            cerrar()
            self.entrada_codigo.delete(0, "end")
            self.entrada_codigo.insert(0, codigo)
            self.escaneo_codigo()

        def modificar():
            codigo = seleccionado()
            if codigo is not None:
                cerrar()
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
            productos[:] = _indexar(obtener_todos_los_productos())
            cargar()

        editar = ctk.CTkFrame(v, fg_color="transparent")
        editar.grid(row=4, column=0, pady=6)
        Boton(editar, "Modificar Producto", modificar, "editar", width=190).pack(
            side="left", padx=6
        )
        Boton(editar, "Eliminar Producto", eliminar, "eliminar", width=190).pack(
            side="left", padx=6
        )
        pie = ctk.CTkFrame(v, fg_color="transparent")
        pie.grid(row=5, column=0, sticky="ew", padx=12, pady=(0, 10))
        Boton(pie, "ENTER - Aceptar", aceptar, "guardar", "exito", width=240, height=44).pack(
            side="left"
        )
        Boton(pie, "ESC - Cancelar", cerrar, "cancelar", width=200, height=44).pack(side="right")

        def al_escribir(event):
            if event.keysym not in ("Up", "Down", "Return", "KP_Enter", "Escape"):
                cargar()

        ent.bind("<KeyRelease>", al_escribir)
        ent.bind("<Up>", lambda e: mover(-1))
        ent.bind("<Down>", lambda e: mover(1))
        ent.bind("<Escape>", cerrar)
        tb.bind("<Escape>", cerrar)
        tb.bind("<Double-1>", lambda e: aceptar() if tb.identify_row(e.y) else None)
        v.bind("<Return>", aceptar)
        v.bind("<Escape>", cerrar)
        v.protocol("WM_DELETE_WINDOW", cerrar)

        refrescar()
