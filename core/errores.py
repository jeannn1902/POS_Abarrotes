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
