import pytest

from core import config, db


@pytest.fixture(autouse=True)
def bd_temporal(tmp_path, monkeypatch):
    """Redirige SQLite y respaldos a una carpeta limpia por cada prueba."""
    ruta_bd = tmp_path / "test_pos_abarrotes.db"
    ruta_respaldos = tmp_path / "respaldos"
    monkeypatch.setattr(config, "DB_PATH", ruta_bd)
    monkeypatch.setattr(config, "RESPALDOS_DIR", ruta_respaldos)
    db.inicializar_bd()
    yield ruta_bd
