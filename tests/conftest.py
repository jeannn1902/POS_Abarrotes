import pytest

import database


@pytest.fixture(autouse=True)
def bd_temporal(tmp_path, monkeypatch):
    """Redirige SQLite a una BD limpia por cada prueba."""
    ruta_bd = tmp_path / "test_pos_abarrotes.db"
    monkeypatch.setattr(database, "DB_PATH", str(ruta_bd))
    database.inicializar_bd()
    yield ruta_bd
