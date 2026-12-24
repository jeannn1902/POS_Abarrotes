import pytest

from core.departamentos import (
    actualizar_departamento,
    agregar_departamento,
    buscar_departamento_por_id,
    eliminar_departamento,
    obtener_departamentos,
)


def test_crud_departamentos():
    dep = agregar_departamento("Bebidas")
    assert dep["nombre"] == "Bebidas"
    assert dep["activo"] is True

    with pytest.raises(ValueError):
        agregar_departamento("bebidas")

    assert buscar_departamento_por_id(dep["id"])["nombre"] == "Bebidas"

    assert actualizar_departamento(dep["id"], "Refrescos y Bebidas") is True
    lista = obtener_departamentos()
    assert len(lista) == 1
    assert lista[0]["nombre"] == "Refrescos y Bebidas"

    assert eliminar_departamento(dep["id"]) is True
    assert obtener_departamentos() == []

    reactivado = agregar_departamento("Refrescos y Bebidas")
    assert reactivado["id"] == dep["id"]
    assert reactivado["activo"] is True
