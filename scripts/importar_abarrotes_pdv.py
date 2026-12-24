"""Script CLI para restaurar un .fbk de Firebird e importar el catálogo a SQLite."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from core.importador import importar_catalogo  # noqa: E402


def restaurar_fbk(
    ruta_fbk: Path,
    ruta_fdb: Path,
    usuario: str,
    password: str,
    gbak: str = "gbak",
) -> None:
    """Restaura un respaldo Firebird (.fbk) hacia un archivo .fdb."""
    ejecutable = shutil.which(gbak) or gbak
    comando = [
        ejecutable,
        "-c",
        "-user",
        usuario,
        "-password",
        password,
        str(ruta_fbk),
        str(ruta_fdb),
    ]
    resultado = subprocess.run(comando, capture_output=True, text=True, check=False)
    if resultado.returncode != 0:
        raise RuntimeError(
            f"Falló gbak al restaurar '{ruta_fbk}':\n{resultado.stderr or resultado.stdout}"
        )


def leer_firebird(
    ruta_fdb: Path,
    usuario: str,
    password: str,
    charset: str,
    fb_library: str | None = None,
):
    """Lee DEPARTAMENTOS y PRODUCTOS desde un archivo .fdb usando la librería fdb."""
    try:
        import fdb  # pyright: ignore[reportMissingImports]
    except ImportError as error:
        raise RuntimeError(
            "Falta la librería 'fdb'. Instálala con:\n"
            "  pip install -r requirements-importador.txt\n"
            "Nota: si tu Firebird es de 32 bits, usa Python de 32 bits."
        ) from error

    if fb_library:
        fdb.load_api(fb_library)

    conexion = fdb.connect(
        dsn=str(ruta_fdb),
        user=usuario,
        password=password,
        charset=charset,
    )

    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT ID, NOMBRE FROM DEPARTAMENTOS")
        departamentos = [
            {"ID": fila[0], "NOMBRE": fila[1]}
            for fila in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT CODIGO, DESCRIPCION, TVENTA, PCOSTO, PVENTA,
                   MAYOREO, DEPT, DINVENTARIO, DINVMINIMO
            FROM PRODUCTOS
            """
        )
        columnas = [
            "CODIGO",
            "DESCRIPCION",
            "TVENTA",
            "PCOSTO",
            "PVENTA",
            "MAYOREO",
            "DEPT",
            "DINVENTARIO",
            "DINVMINIMO",
        ]
        productos = [dict(zip(columnas, fila, strict=True)) for fila in cursor.fetchall()]
    finally:
        conexion.close()

    return departamentos, productos


def imprimir_reporte(reporte: dict) -> None:
    titulo = (
        "REPORTE DE PRUEBA (sin guardar)"
        if reporte["modo_prueba"]
        else "REPORTE DE IMPORTACIÓN"
    )
    print(f"\n=== {titulo} ===")
    if reporte["respaldo"]:
        print(f"Respaldo previo: {reporte['respaldo']}")
    print(f"Departamentos creados: {reporte['departamentos_creados']}")
    print(f"Productos insertados:  {reporte['insertados']}")
    print(f"Productos actualizados:{reporte['actualizados']}")
    print(f"Productos omitidos:    {len(reporte['omitidos'])}")
    print(f"Errores:               {len(reporte['errores'])}")

    if reporte["omitidos"]:
        print("\nCódigos omitidos (ya existían):")
        for codigo in reporte["omitidos"][:20]:
            print(f"  - {codigo}")
        if len(reporte["omitidos"]) > 20:
            print(f"  ... y {len(reporte['omitidos']) - 20} más.")

    if reporte["errores"]:
        print("\nFilas con error:")
        for err in reporte["errores"][:20]:
            print(f"  ! {err}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Importa departamentos y productos desde un respaldo de Abarrotes PDV."
    )
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--fbk", type=Path, help="Ruta al respaldo Firebird (.fbk)")
    grupo.add_argument("--fdb", type=Path, help="Ruta a una base Firebird ya restaurada (.fdb)")
    parser.add_argument("--usuario", default="SYSDBA", help="Usuario Firebird (default: SYSDBA)")
    parser.add_argument("--password", default="masterkey", help="Contraseña Firebird")
    parser.add_argument("--charset", default="WIN1252", help="Codificación (default: WIN1252)")
    parser.add_argument("--gbak", default="gbak", help="Ruta a gbak.exe si no está en PATH")
    parser.add_argument(
        "--fbclient",
        default=None,
        help="Ruta a fbclient.dll o fbembed.dll si no está en el PATH",
    )
    parser.add_argument(
        "--actualizar",
        action="store_true",
        help="Sobrescribe productos cuyo código ya exista en la app",
    )
    parser.add_argument(
        "--prueba",
        action="store_true",
        help="Ejecuta validación y muestra el resumen sin modificar la base de datos",
    )
    args = parser.parse_args()

    if args.fbk:
        if not args.fbk.exists():
            print(f"No se encontró el archivo: {args.fbk}", file=sys.stderr)
            return 1
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta_fdb = Path(tmpdir) / "restaurada.fdb"
            restaurar_fbk(args.fbk, ruta_fdb, args.usuario, args.password, gbak=args.gbak)
            departamentos, productos = leer_firebird(
                ruta_fdb,
                args.usuario,
                args.password,
                args.charset,
                fb_library=args.fbclient,
            )
    else:
        if not args.fdb.exists():
            print(f"No se encontró el archivo: {args.fdb}", file=sys.stderr)
            return 1
        departamentos, productos = leer_firebird(
            args.fdb,
            args.usuario,
            args.password,
            args.charset,
            fb_library=args.fbclient,
        )

    reporte = importar_catalogo(
        departamentos,
        productos,
        actualizar=args.actualizar,
        hacer_respaldo=not args.prueba,
        modo_prueba=args.prueba,
    )
    imprimir_reporte(reporte)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
