
# ======================================================================
# NOMBRE: Jeancarlo Perez Perez
# PROYECTO: POS_Abarrotes
# FECHA: 10 de noviembre del 2026
# ARCHIVO: database.py
# ======================================================================

import json
import os
import sqlite3
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

# ======================================================================
# CONFIGURACION
# ======================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "pos_abarrotes.db")


# ======================================================================
# CONEXION A LA BASE DE DATOS
# ======================================================================

def conectar():

    conexion = sqlite3.connect(DB_PATH)

    conexion.row_factory = sqlite3.Row

    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


# ======================================================================
# CONVERSION DE PESOS A CENTAVOS
# ======================================================================

def a_centavos(valor):

    importe = Decimal(str(valor))

    return int(
        (importe * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


# ======================================================================
# INICIALIZAR BASE DE DATOS
# ======================================================================

def inicializar_bd():

    conexion = conectar()

    try:

        cursor = conexion.cursor()

        # ==============================================================
        # TABLA PRODUCTOS
        # ==============================================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (

                codigo TEXT PRIMARY KEY,

                nombre TEXT NOT NULL,

                precio_compra INTEGER NOT NULL,

                precio_venta INTEGER NOT NULL,

                stock INTEGER NOT NULL

            )
        """)

        # ==============================================================
        # TABLA VENTAS
        # ==============================================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                id_venta TEXT NOT NULL,

                fecha TEXT NOT NULL,

                total INTEGER NOT NULL,

                efectivo INTEGER NOT NULL,

                cambio INTEGER NOT NULL

            )
        """)

        # ==============================================================
        # TABLA DETALLES DE VENTA
        # ==============================================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS detalle_venta (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                venta_id INTEGER NOT NULL,

                codigo TEXT NOT NULL,

                nombre TEXT NOT NULL,

                cantidad INTEGER NOT NULL,

                precio_unitario INTEGER NOT NULL,

                subtotal INTEGER NOT NULL,

                FOREIGN KEY (venta_id)

                    REFERENCES ventas(id)

                    ON DELETE CASCADE

            )
        """)

        # ==============================================================
        # TABLA CONTROL DE MIGRACIONES
        # ==============================================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS migraciones (

                archivo TEXT PRIMARY KEY,

                fecha TEXT NOT NULL,

                registros INTEGER NOT NULL

            )
        """)

        # ==============================================================
        # INDICES
        # ==============================================================

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_detalle_venta_venta_id

            ON detalle_venta(venta_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ventas_fecha

            ON ventas(fecha)
        """)

        conexion.commit()

        print("Base de datos inicializada correctamente.")

    except Exception:

        conexion.rollback()

        raise

    finally:

        conexion.close()


# ======================================================================
# MIGRAR INVENTARIO
# ======================================================================

def migrar_inventario():

    ruta = os.path.join(BASE_DIR, "inventario.json")

    if not os.path.exists(ruta):

        print("No existe inventario.json")

        return

    try:

        with open(ruta, "r", encoding="utf-8") as archivo:

            productos = json.load(archivo)

    except json.JSONDecodeError:

        print("Error: inventario.json contiene información inválida.")

        return

    if not isinstance(productos, list):

        print("Error: el inventario no contiene una lista.")

        return

    conexion = conectar()

    try:

        for producto in productos:

            conexion.execute("""

                INSERT OR IGNORE INTO productos (

                    codigo,
                    nombre,
                    precio_compra,
                    precio_venta,
                    stock

                )

                VALUES (?, ?, ?, ?, ?)

            """, (

                str(producto["codigo"]),

                producto["nombre"],

                a_centavos(producto["precio_compra"]),

                a_centavos(producto["precio_venta"]),

                int(producto["stock"])

            ))

        conexion.commit()

        print(
            f"Inventario procesado: {len(productos)} productos."
        )

    except Exception:

        conexion.rollback()

        raise

    finally:

        conexion.close()


# ======================================================================
# MIGRAR HISTORIAL DE VENTAS
# ======================================================================

def migrar_ventas():

    ruta = os.path.join(BASE_DIR, "ventas.json")

    if not os.path.exists(ruta):

        print("No existe ventas.json")

        return

    # ==============================================================
    # LEER ARCHIVO JSON
    # ==============================================================

    try:

        with open(ruta, "r", encoding="utf-8") as archivo:

            ventas = json.load(archivo)

    except json.JSONDecodeError:

        print("Error: ventas.json contiene información inválida.")

        return

    if not isinstance(ventas, list):

        print("Error: el archivo de ventas no contiene una lista.")

        return

    conexion = conectar()

    try:

        # ==========================================================
        # VERIFICAR SI YA SE MIGRO EL HISTORIAL
        # ==========================================================

        migracion = conexion.execute("""

            SELECT archivo

            FROM migraciones

            WHERE archivo = ?

        """, ("ventas.json",)).fetchone()

        if migracion:

            print("El historial de ventas ya fue migrado.")

            return

        print(
            f"Ventas encontradas para migrar: {len(ventas)}"
        )

        # ==========================================================
        # PROCESAR VENTAS
        # ==============================================================

        for venta in ventas:

            id_original = str(venta.get("id_venta", ""))

            fecha = str(venta.get("fecha", ""))

            total = a_centavos(venta.get("total", 0))

            efectivo = a_centavos(venta.get("efectivo", 0))

            cambio = a_centavos(venta.get("cambio", 0))

            # ======================================================
            # INSERTAR VENTA
            # ======================================================

            cursor = conexion.execute("""

                INSERT INTO ventas (

                    id_venta,
                    fecha,
                    total,
                    efectivo,
                    cambio

                )

                VALUES (?, ?, ?, ?, ?)

            """, (

                id_original,
                fecha,
                total,
                efectivo,
                cambio

            ))

            venta_id = cursor.lastrowid

            # ======================================================
            # RECUPERAR PRODUCTOS DE LA VENTA
            # ======================================================

            items = venta.get("items") or venta.get("productos") or []

            if not isinstance(items, list):

                raise ValueError(
                    f"Los productos de la venta {id_original} "
                    "no tienen un formato válido."
                )

            # ======================================================
            # PROCESAR DETALLES
            # ======================================================

            for item in items:

                codigo = str(item.get("codigo", ""))

                nombre = item.get("nombre", "")

                cantidad = int(item.get("cantidad", 0))

                if cantidad <= 0:

                    raise ValueError(
                        f"Cantidad inválida en producto {codigo}, "
                        f"venta {id_original}."
                    )

                # ==================================================
                # RECUPERAR NOMBRE DEL PRODUCTO
                # ==================================================

                if not nombre:

                    producto = conexion.execute("""

                        SELECT nombre

                        FROM productos

                        WHERE codigo = ?

                    """, (codigo,)).fetchone()

                    if producto:

                        nombre = producto["nombre"]

                    else:

                        nombre = "Producto desconocido"

                # ==================================================
                # RECUPERAR PRECIO E IMPORTE
                # ==================================================

                precio = item.get(
                    "precio",
                    item.get("precio_unitario")
                )

                importe = item.get(
                    "importe",
                    item.get("subtotal")
                )

                # ==================================================
                # DETERMINAR PRECIO UNITARIO
                # ==================================================

                if precio is not None:

                    precio_unitario = a_centavos(precio)

                elif importe is not None:

                    precio_unitario = a_centavos(
                        Decimal(str(importe)) / cantidad
                    )

                elif len(items) == 1:

                    precio_unitario = a_centavos(
                        Decimal(str(venta["total"])) / cantidad
                    )

                else:

                    # Recuperar precio desde el inventario

                    producto = conexion.execute("""

                        SELECT precio_venta

                        FROM productos

                        WHERE codigo = ?

                    """, (codigo,)).fetchone()

                    if producto:

                        precio_unitario = producto["precio_venta"]

                    else:

                        raise ValueError(
                            f"No se puede recuperar el precio "
                            f"del producto {codigo} "
                            f"en la venta {id_original}."
                        )

                # ==================================================
                # DETERMINAR SUBTOTAL
                # ==================================================

                if importe is not None:

                    subtotal = a_centavos(importe)

                else:

                    subtotal = precio_unitario * cantidad

                # ==================================================
                # INSERTAR DETALLE DE VENTA
                # ==================================================

                conexion.execute("""

                    INSERT INTO detalle_venta (

                        venta_id,
                        codigo,
                        nombre,
                        cantidad,
                        precio_unitario,
                        subtotal

                    )

                    VALUES (?, ?, ?, ?, ?, ?)

                """, (

                    venta_id,
                    codigo,
                    nombre,
                    cantidad,
                    precio_unitario,
                    subtotal

                ))

                print(
                    f"  Producto: {codigo} | "
                    f"Cantidad: {cantidad} | "
                    f"Subtotal: ${subtotal / 100:.2f}"
                )

            print(
                f"Venta procesada: {id_original} -> {venta_id}"
            )

        # ==========================================================
        # REGISTRAR MIGRACION COMPLETADA
        # ==============================================================

        conexion.execute("""

            INSERT INTO migraciones (

                archivo,
                fecha,
                registros

            )

            VALUES (?, ?, ?)

        """, (

            "ventas.json",

            datetime.now().isoformat(timespec="seconds"),

            len(ventas)

        ))

        # ==========================================================
        # CONFIRMAR TODA LA MIGRACION
        # ==============================================================

        conexion.commit()

        print("\nMigración de ventas completada correctamente.")

        print(
            f"Ventas migradas: {len(ventas)}"
        )

    except Exception as error:

        conexion.rollback()

        print("\nERROR DURANTE LA MIGRACION:")

        print(error)

        raise

    finally:

        conexion.close()


# ======================================================================
# CONSULTAR PRODUCTOS
# ======================================================================

def consultar_productos():

    conexion = conectar()

    try:

        productos = conexion.execute("""

            SELECT *

            FROM productos

            ORDER BY nombre

        """).fetchall()

        print("\n========== INVENTARIO ==========")

        for producto in productos:

            print(dict(producto))

    finally:

        conexion.close()


# ======================================================================
# CONSULTAR RESUMEN DE BASE DE DATOS
# ======================================================================

def consultar_resumen():

    conexion = conectar()

    try:

        productos = conexion.execute("""

            SELECT COUNT(*)

            FROM productos

        """).fetchone()[0]

        ventas = conexion.execute("""

            SELECT COUNT(*)

            FROM ventas

        """).fetchone()[0]

        detalles = conexion.execute("""

            SELECT COUNT(*)

            FROM detalle_venta

        """).fetchone()[0]

        print("\n========== RESUMEN BD ==========")

        print(f"Productos: {productos}")

        print(f"Ventas: {ventas}")

        print(f"Detalles de venta: {detalles}")

        print("================================")

    finally:

        conexion.close()


# ======================================================================
# EJECUCION PRINCIPAL
# ======================================================================

if __name__ == "__main__":

    inicializar_bd()

    print("\n========== MIGRACION ==========\n")

    migrar_inventario()

    migrar_ventas()

    consultar_productos()

    consultar_resumen()