"""
Módulo: scripts/seed_productos.py
Descripción: Carga productos de ejemplo en pos_abarrotes.db sin duplicarlos.
Ejecución: python -m scripts.seed_productos
"""

from database import inicializar_bd
from logica_pos import agregar_producto

PRODUCTOS_DEMO = [
    ("75010001", "Sabritas Sal 45g", 13.00, 18.50, 30),
    ("00123", "Bolillo tradicional", 1.50, 3.00, 50),
    ("111", "Coca Cola 600ml", 14.00, 20.00, 24),
    ("222", "Gansito Marinela", 16.00, 25.00, 12),
    ("333", "Mazapán de la Rosa", 4.50, 8.00, 40),
]


def cargar_demo():
    inicializar_bd()
    agregados = 0
    omitados = 0

    for codigo, nombre, p_compra, p_venta, stock in PRODUCTOS_DEMO:
        try:
            agregar_producto(codigo, nombre, p_compra, p_venta, stock)
            print(f"  [AGREGADO] {codigo} - {nombre}")
            agregados += 1
        except ValueError as e:
            if "ya existe" in str(e).lower():
                print(f"  [OMITIDO]  {codigo} - {nombre} (ya existía)")
                omitados += 1
            else:
                print(f"  [ERROR]   {codigo} - {nombre}: {e}")

    print(f"\nListo: {agregados} agregados, {omitados} omitidos.")


if __name__ == "__main__":
    cargar_demo()
