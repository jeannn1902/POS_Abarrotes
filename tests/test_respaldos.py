import sqlite3

from core.productos import agregar_producto
from core.respaldos import crear_respaldo, limpiar_respaldos_antiguos


def test_crear_respaldo_consistente(bd_temporal, tmp_path):
    agregar_producto("555", "Café", 30.0, 48.0, 4)
    destino = tmp_path / "respaldos"

    copia = crear_respaldo(ruta_origen=bd_temporal, carpeta_destino=destino, motivo="test")
    assert copia is not None
    assert copia.exists()

    with sqlite3.connect(copia) as conn:
        fila = conn.execute("SELECT nombre, stock FROM productos WHERE codigo = '555'").fetchone()
    assert fila == ("Café", 4000)


def test_limpiar_respaldos_conserva_los_mas_recientes(tmp_path):
    carpeta = tmp_path / "respaldos"
    carpeta.mkdir()
    for i in range(5):
        archivo = carpeta / f"pos_respaldo_auto_20261220_00000{i}.db"
        archivo.write_bytes(b"ok")

    limpiar_respaldos_antiguos(carpeta, max_respaldos=2)
    restantes = list(carpeta.glob("pos_respaldo_*.db"))
    assert len(restantes) == 2
