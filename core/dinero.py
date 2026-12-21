"""Utilidades exactas para importes monetarios en pesos y centavos."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def parse_pesos(valor) -> Decimal:
    """Convierte un texto o número en pesos (admite '$' y ',') a Decimal con 2 decimales."""
    if valor is None:
        raise ValueError("El importe debe ser numérico.")
    if isinstance(valor, str):
        texto = valor.replace("$", "").replace(",", "").strip()
        if not texto:
            raise ValueError("El importe no puede estar vacío.")
    else:
        texto = str(valor)

    try:
        importe = Decimal(texto)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El importe debe ser numérico.") from None

    return importe.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def a_centavos(valor) -> int:
    """Convierte un importe en pesos a centavos enteros."""
    importe = parse_pesos(valor)
    return int((importe * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def a_pesos(centavos: int) -> Decimal:
    """Convierte centavos enteros a Decimal con dos decimales."""
    return (Decimal(int(centavos)) / Decimal(100)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
