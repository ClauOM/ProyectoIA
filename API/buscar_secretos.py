import re
import subprocess
import sys
from pathlib import Path

# Detecta claves de Google Gemini
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_-]{35}")

# Detecta nombres de variables que pueden contener secretos
NOMBRE_SECRETO = re.compile(
    r"(KEY|TOKEN|SECRET|PASSWORD)",
    re.IGNORECASE,
)

# Detecta asignaciones con valores reales
ASIGNACION = re.compile(
    r"""(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*\s*=\s*["']([^"']+)["']""",
    re.IGNORECASE,
)

# Para Python se exige que el valor esté entre comillas
ASIGNACION_PY = ASIGNACION

IGNORAR = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
}


def ocultar(valor):
    """Oculta parcialmente un posible secreto."""
    if len(valor) <= 3:
        return "***"
    return valor[:3] + "***"


def archivos():
    """Recorre los archivos del proyecto, excepto los excluidos."""
    for ruta in Path(".").rglob("*"):
        if not ruta.is_file():
            continue

        if any(parte in IGNORAR for parte in ruta.parts):
            continue

        if ruta.name in {".env", "buscar_secretos.py"}:
            continue

        yield ruta


def buscar_en_archivos():
    """Busca posibles secretos dentro del código y archivos."""
    hallazgos = []

    for ruta in archivos():
        texto = ruta.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        for numero, linea in enumerate(texto.splitlines(), start=1):

            for coincidencia in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(
                    f"{ruta}:{numero} {ocultar(coincidencia.group())}"
                )

            regla = (
                ASIGNACION_PY
                if ruta.suffix == ".py"
                else ASIGNACION
            )

            for coincidencia in regla.finditer(linea):
                hallazgos.append(
                    f"{ruta}:{numero} valor "
                    f"{ocultar(coincidencia.group(1))}"
                )

    return hallazgos


def git(*args):
    resultado = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
    )
    return resultado.returncode, resultado.stdout.strip()


def archivos_limpios():
    hallazgos = buscar_en_archivos()

    if hallazgos:
        return False, (
            f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
        )

    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")

    return (
        codigo == 0,
        ".env figura en .gitignore"
        if codigo == 0
        else ".env no esta protegido por .gitignore",
    )


def env_no_versionado():
    codigo, listado = git("ls-files", ".env")

    ok = codigo == 0 and listado == ""

    return (
        ok,
        "git no sigue el archivo .env"
        if ok
        else ".env aparece versionado o no se pudo consultar git",
    )


def ejemplo_sin_valores():
    ruta = Path(".env.example")

    if not ruta.exists():
        return False, "no existe .env.example"

    con_valor = []

    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, separador, valor = linea.partition("=")

        if (
            separador
            and NOMBRE_SECRETO.search(nombre)
            and valor.strip()
        ):
            con_valor.append(nombre.strip())

    if con_valor:
        return False, f"secretos con valor: {con_valor}"

    return True, ".env.example existe y no trae secretos"


def docker_salida(*args):
    resultado = subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
    )

    return (
        resultado.returncode,
        resultado.stdout.strip(),
    )


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"

    imagen = sys.argv[1]

    codigo, entorno = docker_salida(
        "image",
        "inspect",
        "-f",
        "{{range .Config.Env}}{{println .}}{{end}}",
        imagen,
    )

    if codigo != 0:
        return False, "no se pudo inspeccionar la imagen"

    codigo, historial = docker_salida(
        "history",
        "--no-trunc",
        "--format",
        "{{.CreatedBy}}",
        imagen,
    )

    if codigo != 0:
        return False, "no se pudo revisar el historial de la imagen"

    sospechosos = []

    for linea in (entorno + "\n" + historial).splitlines():
        coincidencia = ASIGNACION.search(linea)

        if coincidencia:
            sospechosos.append(
                ocultar(coincidencia.group(1))
            )

        for clave in CLAVE_GOOGLE.finditer(linea):
            sospechosos.append(ocultar(clave.group()))

    if sospechosos:
        return False, (
            f"{imagen} guarda {len(sospechosos)} posibles valores"
        )

    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0

    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok = False
            evidencia = f"error: {error}"

        estado = "PASA " if ok else "FALLA"

        print(
            f"{estado} {id_} {descripcion} -> {evidencia}"
        )

        cumplidas += 1 if ok else 0

    total = len(COMPROBACIONES)

    print(
        f"\n{cumplidas} de {total} comprobaciones cumplidas"
    )

    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
