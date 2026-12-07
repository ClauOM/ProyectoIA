
import subprocess
import sys
from pathlib import Path

ARCHIVOS = [
    "compose.yaml",
    "Dockerfile",
    "requirements.txt",
    ".dockerignore",
    ".gitignore",
    ".env.example",
    "README.md",
    "buscar_secretos.py",
    "verificar_stack.py",
    "interfaz/main.py",
    "interfaz/Dockerfile",
    "interfaz/requirements.txt",
    "interfaz/.dockerignore",
    "docs/verificacion_cruzada.md",
]

def comprobar_archivos():
    faltantes = [
        archivo for archivo in ARCHIVOS
        if not Path(archivo).is_file()
    ]

    return (
        not faltantes,
        f"Archivos faltantes: {faltantes}"
        if faltantes else "Todos los archivos existen"
    )


def comprobar_compose():
    resultado = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        capture_output=True,
        text=True,
    )

    if resultado.returncode != 0:
        return False, "No se pudo leer compose.yaml"

    import json
    datos = json.loads(resultado.stdout)
    servicios = datos.get("services", {})

    if len(servicios) < 2:
        return False, "Se necesitan al menos dos servicios"

    if any(
        servicio.get("image", "").endswith(":latest")
        for servicio in servicios.values()
    ):
        return False, "No se permite utilizar latest"

    if not any(
        "depends_on" in servicio
        for servicio in servicios.values()
    ):
        return False, "Falta declarar depends_on"

    return True, f"Servicios encontrados: {list(servicios)}"


def comprobar_readme():
    ruta = Path("README.md")

    if not ruta.exists():
        return False, "No existe README.md"

    texto = ruta.read_text(encoding="utf-8")

    secciones = [
        "Requisitos",
        "Configuración",
        "Cómo arrancar",
        "Cómo comprobar que funciona",
        "Cómo detener",
        "Problemas frecuentes",
    ]

    faltantes = [
        seccion for seccion in secciones
        if f"## {seccion}" not in texto
    ]

    return (
        not faltantes,
        f"Secciones faltantes: {faltantes}"
        if faltantes else "Las seis secciones están presentes"
    )


def comprobar_env():
    ejemplo = Path(".env.example")
    gitignore = Path(".gitignore")

    if not ejemplo.exists() or not gitignore.exists():
        return False, "Falta .env.example o .gitignore"

    texto = gitignore.read_text(encoding="utf-8")

    return (
        ".env" in texto.splitlines(),
        ".env está excluido de Git"
        if ".env" in texto.splitlines()
        else ".env no está excluido de Git",
    )


COMPROBACIONES = [
    ("ENT-1", "Archivos requeridos", comprobar_archivos),
    ("ENT-2", "Composición Docker", comprobar_compose),
    ("ENT-3", "Secciones del README", comprobar_readme),
    ("ENT-4", "Protección de variables", comprobar_env),
]


def ejecutar():
    cumplidas = 0

    for codigo, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok = False
            evidencia = str(error)

        print(
            f"{'PASA' if ok else 'FALLA'} "
            f"{codigo} {descripcion} -> {evidencia}"
        )

        cumplidas += int(ok)

    total = len(COMPROBACIONES)

    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")

    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
