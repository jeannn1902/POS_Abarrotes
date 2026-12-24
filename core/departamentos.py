"""Gestión del catálogo de departamentos."""

from core.db import conectar


def _validar_nombre(nombre: str) -> str:
    limpio = str(nombre).strip()
    if not limpio:
        raise ValueError("El nombre del departamento no puede estar vacío.")
    return limpio


def obtener_departamentos(incluir_inactivos: bool = False) -> list[dict]:
    sql = "SELECT id, nombre, activo FROM departamentos"
    if not incluir_inactivos:
        sql += " WHERE activo = 1"
    sql += " ORDER BY nombre"
    with conectar() as conexion:
        filas = conexion.execute(sql).fetchall()
    return [
        {"id": int(f["id"]), "nombre": f["nombre"], "activo": bool(f["activo"])}
        for f in filas
    ]


def buscar_departamento_por_id(
    departamento_id: int, incluir_inactivos: bool = False
) -> dict | None:
    sql = "SELECT id, nombre, activo FROM departamentos WHERE id = ?"
    if not incluir_inactivos:
        sql += " AND activo = 1"
    with conectar() as conexion:
        fila = conexion.execute(sql, (int(departamento_id),)).fetchone()
    if fila is None:
        return None
    return {"id": int(fila["id"]), "nombre": fila["nombre"], "activo": bool(fila["activo"])}


def agregar_departamento(nombre: str) -> dict:
    limpio = _validar_nombre(nombre)
    with conectar() as conexion:
        existente = conexion.execute(
            "SELECT id, activo FROM departamentos WHERE nombre = ? COLLATE NOCASE",
            (limpio,),
        ).fetchone()
        if existente is not None:
            if int(existente["activo"]) == 1:
                raise ValueError(f"Ya existe el departamento '{limpio}'.")
            conexion.execute(
                "UPDATE departamentos SET nombre = ?, activo = 1 WHERE id = ?",
                (limpio, int(existente["id"])),
            )
            return {"id": int(existente["id"]), "nombre": limpio, "activo": True}

        cursor = conexion.execute(
            "INSERT INTO departamentos (nombre, activo) VALUES (?, 1)",
            (limpio,),
        )
        return {"id": int(cursor.lastrowid), "nombre": limpio, "activo": True}


def actualizar_departamento(departamento_id: int, nombre: str) -> bool:
    limpio = _validar_nombre(nombre)
    dep_id = int(departamento_id)
    with conectar() as conexion:
        duplicado = conexion.execute(
            "SELECT id FROM departamentos WHERE nombre = ? COLLATE NOCASE AND id != ?",
            (limpio, dep_id),
        ).fetchone()
        if duplicado is not None:
            raise ValueError(f"Ya existe el departamento '{limpio}'.")

        cursor = conexion.execute(
            "UPDATE departamentos SET nombre = ? WHERE id = ? AND activo = 1",
            (limpio, dep_id),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"No se encontró el departamento con id {dep_id}.")
    return True


def eliminar_departamento(departamento_id: int) -> bool:
    """Desactiva el departamento y desvincula sus productos activos."""
    dep_id = int(departamento_id)
    with conectar() as conexion:
        cursor = conexion.execute(
            "UPDATE departamentos SET activo = 0 WHERE id = ? AND activo = 1",
            (dep_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError("El departamento a eliminar no existe.")
        conexion.execute(
            "UPDATE productos SET departamento_id = NULL WHERE departamento_id = ?",
            (dep_id,),
        )
    return True
