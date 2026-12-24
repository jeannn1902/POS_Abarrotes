"""Pruebas unitarias para la lógica de ui/cobro.py sin abrir GUI."""

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from ui.cobro import COLOR_ROJO, VentanaCobro, leer_monto
from ui.tema import COLOR_VERDE


def _crear_ventana_falsa(total="100.00", texto_pago="100.00", al_confirmar=None):
    """Construye una instancia de VentanaCobro sin inicializar widgets de Tk."""
    ventana = VentanaCobro.__new__(VentanaCobro)
    ventana.total = Decimal(total)
    ventana.al_confirmar = al_confirmar or MagicMock(return_value=True)
    ventana._procesando = False
    ventana.entrada_pago = MagicMock()
    ventana.entrada_pago.get.return_value = texto_pago
    ventana.lbl_cambio = MagicMock()
    ventana.btn_imprimir = MagicMock()
    ventana.btn_registrar = MagicMock()
    ventana.destroy = MagicMock()
    return ventana


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("100", Decimal("100")),
        ("100.50", Decimal("100.50")),
        ("$1,200.50", Decimal("1200.50")),
        ("  $ 0.00  ", Decimal("0.00")),
        ("", None),
        ("abc", None),
        ("-50", None),
        ("NaN", None),
        ("Infinity", None),
    ],
)
def test_leer_monto(texto, esperado):
    assert leer_monto(texto) == esperado


def test_actualizar_cambio_pago_valido():
    ventana = _crear_ventana_falsa(total="125.50", texto_pago="$200.00")
    ventana._actualizar_cambio()

    ventana.lbl_cambio.configure.assert_called_once_with(
        text="$74.50", text_color=COLOR_VERDE
    )
    ventana.btn_imprimir.configure.assert_called_once_with(state="normal")
    ventana.btn_registrar.configure.assert_called_once_with(state="normal")


def test_actualizar_cambio_pago_insuficiente():
    ventana = _crear_ventana_falsa(total="100.00", texto_pago="80")
    ventana._actualizar_cambio()

    ventana.lbl_cambio.configure.assert_called_once_with(
        text="Faltan $20.00", text_color=COLOR_ROJO
    )
    ventana.btn_imprimir.configure.assert_called_once_with(state="disabled")
    ventana.btn_registrar.configure.assert_called_once_with(state="disabled")


def test_actualizar_cambio_monto_invalido():
    ventana = _crear_ventana_falsa(total="100.00", texto_pago="no-numero")
    ventana._actualizar_cambio()

    ventana.lbl_cambio.configure.assert_called_once_with(
        text="Monto no válido", text_color=COLOR_ROJO
    )
    ventana.btn_imprimir.configure.assert_called_once_with(state="disabled")
    ventana.btn_registrar.configure.assert_called_once_with(state="disabled")


def test_confirmar_exito_cierra_ventana():
    callback = MagicMock(return_value=True)
    ventana = _crear_ventana_falsa(total="50.00", texto_pago="$60.00", al_confirmar=callback)

    resultado = ventana._confirmar(True)

    assert resultado == "break"
    callback.assert_called_once_with(Decimal("60.00"), True)
    ventana.destroy.assert_called_once()


def test_confirmar_rechaza_monto_insuficiente_o_invalido():
    callback = MagicMock(return_value=True)
    ventana = _crear_ventana_falsa(total="50.00", texto_pago="49.99", al_confirmar=callback)

    assert ventana._confirmar(False) == "break"
    callback.assert_not_called()
    ventana.destroy.assert_not_called()


def test_confirmar_evita_doble_cobro_y_libera_si_falla():
    callback = MagicMock(return_value=False)
    ventana = _crear_ventana_falsa(total="50.00", texto_pago="50.00", al_confirmar=callback)

    # Si no se guardó, no destruye la ventana y vuelve a habilitar el reintento
    ventana._confirmar(False)
    assert ventana._procesando is False
    ventana.destroy.assert_not_called()

    # Si ya está procesando, ignora la segunda llamada
    ventana._procesando = True
    ventana._confirmar(True)
    assert callback.call_count == 1
