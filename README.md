# POS_Abarrotes | Punto de Venta

Sistema de punto de venta (POS) de escritorio local desarrollado en **Python**, **CustomTkinter** y **SQLite**, diseñado para tiendas de abarrotes.

## Características principales

- **[F1] Ventas:** Escaneo o captura rápida de productos, cálculo de totales e importes en centavos enteros con conversión a `Decimal`, cálculo de cambio en vivo, artículos varios (`INS`), búsqueda rápida (`F10`), modificación de cantidad (`F5`), entradas/salidas rápidas (`F7`/`F8`), eliminación segura de filas (`DEL`) y cobro con/sin ticket (`F12`). Exige un turno de caja abierto antes de registrar ventas.
- **[F2] Productos:** Alta, búsqueda, edición y eliminación lógica (*soft delete*) preservando códigos con ceros a la izquierda y el historial de ventas. Al volver a registrar un código eliminado, el producto se reactiva y actualiza automáticamente.
- **[F3] Inventario:** Panel de control con KPIs (total de productos, stock suficiente y stock bajo/agotado) y ajustes manuales de entrada/salida con bitácora de movimientos.
- **[F4] Corte de Caja:** Apertura y cierre de turnos con fondo inicial, cálculo de efectivo esperado/contado, detección de sobrantes o faltantes, vinculación directa de ventas por `turno_id` e historial de cortes realizados.
- **Integridad y respaldos:** Esquema de base de datos SQLite versionado (migraciones automáticas hasta v4), transacciones atómicas en ventas y respaldos automáticos antes de migrar.

## Requisitos

- Python 3.10 o superior
- `customtkinter` (ver `requirements.txt`)
- Para desarrollo: `pytest` y `ruff` (ver `requirements-dev.txt`)

## Instalación y ejecución

1. Clona el repositorio y entra a la carpeta del proyecto:
   ```powershell
   git clone <url-de-tu-repositorio>
   cd POS_Abarrotes