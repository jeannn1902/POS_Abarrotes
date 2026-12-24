from decimal import Decimal

import pytest

from core.cantidades import a_cantidad, a_milesimas, formatear_cantidad, parse_cantidad


def test_conversion_milesimas_y_decimal():
    assert a_milesimas(2.5) == 2500
    assert a_milesimas("1.250") == 1250
    assert a_milesimas(3) == 3000
    assert a_milesimas(-0.5) == -500
    assert a_cantidad(2500) == Decimal("2.500")
    assert a_cantidad(0) == Decimal("0.000")


def test_parse_cantidad_y_redondeo():
    assert parse_cantidad("1.2345") == Decimal("1.235")
    assert parse_cantidad("1,000.5") == Decimal("1000.500")


def test_formatear_cantidad():
    assert formatear_cantidad(Decimal("2.500")) == "2.5"
    assert formatear_cantidad(Decimal("3.000")) == "3"
    assert formatear_cantidad(Decimal("0.125")) == "0.125"
    assert formatear_cantidad("1.20") == "1.2"


@pytest.mark.parametrize("valor", ["", "abc", None, True, float("inf")])
def test_cantidad_invalida(valor):
    with pytest.raises(ValueError):
        parse_cantidad(valor)
