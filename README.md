# POS_Abarrotes | Punto de Venta

Sistema de punto de venta (POS) de escritorio local desarrollado en **Python**, **CustomTkinter** y **SQLite**, diseñado para tiendas de abarrotes.

## Características principales

- **[F1] Ventas:** Escaneo o captura rápida de productos, cálculo de totales e importes con `Decimal`, cálculo de cambio en vivo, artículos varios (`INS`), búsqueda rápida (`F10`), modificación de cantidad (`F5`), entradas/salidas rápidas (`F7`/`F8`), eliminación segura de filas (`DEL`) y cobro con/sin ticket (`F12`).
- **[F2] Productos:** Alta, búsqueda, edición y eliminación de productos preservando códigos con ceros a la izquierda.
- **[F3] Inventario:** Panel de control con KPIs (total de productos, stock suficiente y stock bajo/agotado) y ajustes manuales de entrada/salida.
- **[F4] Corte de Caja:** Historial de ventas registradas y resumen de ingresos del turno.

## Requisitos

- Python 3.10 o superior
- `customtkinter` (ver `requirements.txt`)

## Instalación y ejecución

1. Clona el repositorio y entra a la carpeta del proyecto:
   ```powershell
   git clone <url-de-tu-repositorio>
   cd POS_Abarrotes
   ```

2. (Opcional) Crea y activa un entorno virtual:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Instala las dependencias:
   ```powershell
   pip install -r requirements.txt
   ```

4. (Opcional) Carga productos de ejemplo en la base de datos SQLite:
   ```powershell
   python -m scripts.seed_productos
   ```

5. Inicia la aplicación:
   ```powershell
   python interfaz_pos.py
   ```

## Atajos de teclado

| Tecla | Acción |
| :--- | :--- |
| `F1` | Módulo de Ventas |
| `F2` | Módulo de Productos |
| `F3` | Módulo de Inventario |
| `F4` | Módulo de Corte de Caja |
| `F5` | Cambiar cantidad del producto seleccionado |
| `F7` | Entrada rápida de mercancía |
| `F8` | Salida rápida de mercancía |
| `F10` | Buscar producto |
| `F12` | Cobrar venta |
| `INS` | Agregar artículo varios |
| `DEL` | Borrar artículo seleccionado del ticket |

## Estructura del proyecto

- `interfaz_pos.py`: Interfaz gráfica principal y manejo de eventos.
- `logica_pos.py`: Reglas de negocio (productos, stock, cálculos con `Decimal` y ventas).
- `database.py`: Inicialización y conexión con la base de datos SQLite (`pos_abarrotes.db`).
- `scripts/seed_productos.py`: Script para poblar la base de datos con productos de demostración sin duplicarlos.
- `requirements.txt`: Dependencias externas del proyecto.