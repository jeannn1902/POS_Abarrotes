"""Conversión y formato de cantidades usando milésimas enteras (2.5 -> 2500)."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

FACTOR_MILESIMAS = 1000
PRECISION_CANTIDAD = Decimal("0.001")


def parse_cantidad(valor) -> Decimal:
    """Convierte un valor a Decimal con hasta 3 decimales."""
    if isinstance(valor, bool) or valor is None:
        raise ValueError("Cantidad inválida.")

    texto = str(valor).replace(",", "").strip()
    if not texto:
        raise ValueError("Cantidad inválida.")

    try:
        cantidad = Decimal(texto)
    except InvalidOperation as error:
        raise ValueError(f"Cantidad inválida: {valor!r}") from error

    if not cantidad.is_finite():
        raise ValueError(f"Cantidad inválida: {valor!r}")

    return cantidad.quantize(PRECISION_CANTIDAD, rounding=ROUND_HALF_UP)


def a_milesimas(valor) -> int:
    """Convierte una cantidad (Decimal, int, float o str) a milésimas enteras."""
    cantidad = parse_cantidad(valor)
    return int((cantidad * FACTOR_MILESIMAS).to_integral_value(rounding=ROUND_HALF_UP))


def a_cantidad(milesimas: int) -> Decimal:
    """Convierte milésimas enteras a Decimal con 3 decimales."""
    if isinstance(milesimas, bool) or milesimas is None:
        raise ValueError("Valor de milésimas inválido.")
    return (Decimal(int(milesimas)) / Decimal(FACTOR_MILESIMAS)).quantize(
        PRECISION_CANTIDAD, rounding=ROUND_HALF_UP
    )


def formatear_cantidad(valor) -> str:
    """Devuelve la cantidad como texto sin ceros finales innecesarios."""
    cantidad = valor if isinstance(valor, Decimal) else parse_cantidad(valor)
    texto = f"{cantidad.quantize(PRECISION_CANTIDAD, rounding=ROUND_HALF_UP):.3f}"
    return texto.rstrip("0").rstrip(".")
