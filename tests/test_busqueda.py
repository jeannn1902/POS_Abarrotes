"""Pruebas unitarias para los helpers de ui/busqueda.py."""

import pytest

from ui.busqueda import _formatear_stock, _normalizar


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Jamón Serrano", "jamon serrano"),
        ("Cuña Lisa 3x4mm", "cuna lisa 3x4mm"),
        ("AZÚCAR", "azucar"),
        ("Ferretería", "ferreteria"),
        ("   Abrazadera   ", "   abrazadera   "),
        (7501206693971, "7501206693971"),
        ("", ""),
    ],
)
def test_normalizar(texto, esperado):
    assert _normalizar(texto) == esperado


@pytest.mark.parametrize(
    ("stock", "a_granel", "esperado"),
    [
        (18.0, False, "18"),
        (18, False, "18"),
        (0, False, "0"),
        (0.0, True, "0"),
        (12.667, True, "12.667"),
        (1.500, True, "1.5"),
        (3.000, True, "3"),
        (2.5, False, "2.5"),
        ("19.000", False, "19"),
        ("12.667", True, "12.667"),
    ],
)
def test_formatear_stock(stock, a_granel, esperado):
    assert _formatear_stock(stock, a_granel) == esperado
