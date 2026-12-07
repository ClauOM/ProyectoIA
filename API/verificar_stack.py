
import subprocess
import sys
import time
import urllib.request
import urllib.error

COMPROBACIONES = [
    ("STK-1", "Docker Compose disponible"),
    ("STK-2", "Servicios definidos"),
    ("STK-3", "API responde"),
    ("STK-4", "Interfaz responde"),
    ("STK-5", "Interfaz alcanza la API"),
    ("STK-6", "Servicios definidos en Compose"),
    ("STK-7", "Estructura de servicios"),
]


def comando(*args):
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
    )


def comprobar_url(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as respuesta:
            return respuesta.status == 200
    except Exception:
        return False


def ejecutar():
    resultados = []

    docker = comando("docker", "compose", "version")
    resultados.append(
        ("STK-1", "Docker Compose disponible", docker.returncode == 0)
    )

    servicios = comando("docker", "compose", "config", "--services")
    nombres = servicios.stdout.split()

    resultados.append(
        ("STK-2", "Dos servicios definidos", len(nombres) >= 2)
    )

    api_ok = comprobar_url("http://127.0.0.1:8000/salud")
    resultados.append(("STK-3", "API responde", api_ok))

    interfaz_ok = comprobar_url("http://127.0.0.1:8080/salud")
    resultados.append(("STK-4", "Interfaz responde", interfaz_ok))

    conexion_ok = comprobar_url(
        "http://127.0.0.1:8080/preguntar?texto=hola"
    )
    resultados.append(
        ("STK-5", "Interfaz alcanza la API", conexion_ok)
    )

    resultados.append(
        ("STK-6", "API e interfaz presentes",
         "api" in nombres and "interfaz" in nombres)
    )

    estado = comando("docker", "compose", "ps", "--services")
    resultados.append(
        ("STK-7", "Servicios visibles", estado.returncode == 0)
    )

    cumplidas = 0

    for codigo, descripcion, ok in resultados:
        print(
            f"{'PASA' if ok else 'FALLA'} "
            f"{codigo} {descripcion}"
        )
        cumplidas += int(ok)

    print(
        f"\n{cumplidas} de {len(resultados)} comprobaciones cumplidas"
    )

    return cumplidas == len(resultados)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
