"""Excepciones de dominio de POS_ABARROTES."""


class ErrorPOS(ValueError):
    """Error base de reglas de negocio del punto de venta."""


class ProductoDuplicado(ErrorPOS):
    """Se intentó registrar un producto con un código que ya existe."""


class ProductoNoEncontrado(ErrorPOS):
    """El código buscado no existe en el catálogo."""


class StockInsuficiente(ErrorPOS):
    """No hay existencias suficientes para completar la operación."""


class EfectivoInsuficiente(ErrorPOS):
    """El pago recibido es menor que el total de la venta."""


class TurnoYaAbierto(ErrorPOS):
    """Ya existe un turno de caja abierto."""


class NoHayTurnoAbierto(ErrorPOS):
    """Se intentó operar sobre un turno cuando no hay ninguno abierto."""


class TurnoRequerido(ErrorPOS):
    """Se intentó registrar una venta sin tener un turno de caja abierto."""
