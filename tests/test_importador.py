from decimal import Decimal

from core.departamentos import obtener_departamentos
from core.importador import importar_catalogo
from core.productos import buscar_por_codigo

DEPARTAMENTOS_DEMO = [
    {"ID": 3, "NOMBRE": "Materiales"},
    {"ID": 5, "NOMBRE": b"Ferreter\xeda"},  # cp1252
]

PRODUCTOS_DEMO = [
    {
        "CODIGO": "CEMBCO1KG",
        "DESCRIPCION": "Cemento Blanco X Kg",
        "TVENTA": "D",
        "PCOSTO": 10.32,
        "PVENTA": 15.00,
        "MAYOREO": 15.00,
        "DEPT": 3,
        "DINVENTARIO": 12.667,
        "DINVMINIMO": 2,
    },
    {
        "CODIGO": "7501206693971",
        "DESCRIPCION": "Abrazadera Ref 3/4-11/16 Fiero",
        "TVENTA": "U",
        "PCOSTO": 6.90,
        "PVENTA": 14.00,
        "MAYOREO": 13.00,
        "DEPT": 5,
        "DINVENTARIO": 19,
        "DINVMINIMO": 2,
    },
]


def test_importar_catalogo_nuevo(bd_temporal):
    reporte = importar_catalogo(
        DEPARTAMENTOS_DEMO,
        PRODUCTOS_DEMO,
        hacer_respaldo=False,
    )
    assert reporte["departamentos_creados"] == 2
    assert reporte["insertados"] == 2
    assert reporte["actualizados"] == 0
    assert reporte["omitidos"] == []
    assert reporte["errores"] == []

    cemento = buscar_por_codigo("CEMBCO1KG")
    assert cemento is not None
    assert cemento["a_granel"] is True
    assert cemento["stock"] == Decimal("12.667")
    assert cemento["precio_compra"] == Decimal("10.32")
    assert cemento["precio_venta"] == Decimal("15.00")
    assert cemento["precio_mayoreo"] == Decimal("15.00")

    abrazadera = buscar_por_codigo("7501206693971")
    assert abrazadera is not None
    assert abrazadera["a_granel"] is False
    assert abrazadera["stock"] == Decimal("19.000")
    assert abrazadera["precio_mayoreo"] == Decimal("13.00")

    nombres_dep = {d["nombre"] for d in obtener_departamentos()}
    assert "Materiales" in nombres_dep
    assert "Ferretería" in nombres_dep


def test_importar_omite_y_actualiza_duplicados(bd_temporal):
    importar_catalogo(DEPARTAMENTOS_DEMO, PRODUCTOS_DEMO, hacer_respaldo=False)

    modificados = [
        {**PRODUCTOS_DEMO[0], "PVENTA": 18.00, "DINVENTARIO": 5.5},
    ]

    rep_omitir = importar_catalogo(
        DEPARTAMENTOS_DEMO, modificados, actualizar=False, hacer_respaldo=False
    )
    assert rep_omitir["insertados"] == 0
    assert rep_omitir["actualizados"] == 0
    assert rep_omitir["omitidos"] == ["CEMBCO1KG"]
    assert buscar_por_codigo("CEMBCO1KG")["precio_venta"] == Decimal("15.00")

    rep_actualizar = importar_catalogo(
        DEPARTAMENTOS_DEMO, modificados, actualizar=True, hacer_respaldo=False
    )
    assert rep_actualizar["actualizados"] == 1
    assert buscar_por_codigo("CEMBCO1KG")["precio_venta"] == Decimal("18.00")
    assert buscar_por_codigo("CEMBCO1KG")["stock"] == Decimal("5.500")


def test_importar_modo_prueba_no_guarda(bd_temporal):
    reporte = importar_catalogo(
        DEPARTAMENTOS_DEMO,
        PRODUCTOS_DEMO,
        hacer_respaldo=False,
        modo_prueba=True,
    )
    assert reporte["modo_prueba"] is True
    assert reporte["insertados"] == 2
    assert buscar_por_codigo("CEMBCO1KG") is None
    assert obtener_departamentos() == []


def test_importar_reporta_filas_invalidas_sin_detener(bd_temporal):
    con_error = [
        *PRODUCTOS_DEMO,
        {"CODIGO": "", "DESCRIPCION": "Sin código", "TVENTA": "U", "PVENTA": 10},
        {"CODIGO": "MALO1", "DESCRIPCION": "Pieza decimal", "TVENTA": "U", "DINVENTARIO": 1.5},
    ]
    reporte = importar_catalogo(DEPARTAMENTOS_DEMO, con_error, hacer_respaldo=False)
    assert reporte["insertados"] == 2
    assert len(reporte["errores"]) == 2
