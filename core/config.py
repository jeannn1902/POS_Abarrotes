"""Configuración centralizada y rutas de datos para POS_Abarrotes."""

import os
from pathlib import Path

NOMBRE_APP = "POS_Abarrotes"
NOMBRE_TIENDA = "POS Abarrotes"
UMBRAL_STOCK_BAJO = 5  # Valor inicial por defecto para stock_minimo de productos nuevos
MAX_RESPALDOS = 10


def obtener_directorio_datos() -> Path:
    """Devuelve la carpeta de datos del usuario y la crea si no existe."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        base = Path(appdata) / NOMBRE_APP
    else:
        base = Path.home() / ".local" / "share" / NOMBRE_APP.lower()
    base.mkdir(parents=True, exist_ok=True)
    return base


DATA_DIR = obtener_directorio_datos()
DB_PATH = DATA_DIR / "pos_abarrotes.db"
RESPALDOS_DIR = DATA_DIR / "respaldos"
