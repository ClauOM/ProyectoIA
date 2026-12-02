
"""Verificación integral de la ficha y del registro de revisión cruzada."""

from pathlib import Path
import re

from ficha_datos import RUTA, cargar
from verificar_ficha import verificar as verificar_base

REVISION = Path("docs/revision_alcance.md")
MIN_HITOS = 3
MAX_HITOS = 6

def verificar_pendientes(ficha):
    """Comprueba que las secciones 4 y 5 estén completas."""
    errores = []

    for numero in (4, 5):
        texto = ficha[f"texto{numero}"]

        if "[PENDIENTE" in texto or "[COMPLETAR" in texto:
            errores.append(
                f"la seccion {numero} todavia tiene marcas pendientes"
            )

    return errores

def verificar_criterios(ficha):
    """Comprueba los criterios de aceptación y su cobertura."""

    errores = []
    avisos = []

    criterios = ficha["criterios"]
    existentes = set(ficha["rf"]) | set(ficha["rnf"])

    escritos = len(
        re.findall(r"(?m)^- CA", ficha["texto4"])
    )

    if not criterios:
        errores.append("la seccion 4 no tiene criterios de aceptacion")

    if escritos != len(criterios):
        errores.append(
            "hay criterios que no siguen el formato "
            "'- CA-NN (RF-NN): texto'"
        )

    cubiertos = set()
    ids_ca = set()

    for criterio in criterios:
        ids_ca.add(criterio["id"])

        for rid in criterio["cubre"]:
            if rid not in existentes:
                errores.append(
                    f"{criterio['id']} cubre {rid}, que no existe"
                )

            cubiertos.add(rid)

        if not re.search(r'\d|"', criterio["texto"]):
            avisos.append(
                f"{criterio['id']} no tiene ningun dato concreto"
            )

    # Todos los requisitos imprescindibles y no funcionales
    # deben tener al menos un criterio de aceptación.
    exigidos = (
        ficha["cajones"]["Imprescindible"]
        + list(ficha["rnf"])
    )

    for rid in exigidos:
        if rid not in cubiertos:
            errores.append(
                f"{rid} no tiene criterio de aceptacion"
            )

    # Debe existir al menos un caso negativo.
    if not re.search(
        r"(?i)no encuentra|informacion insuficiente|"
        r"dato invalido|consulta_bloqueada|abstencion",
        ficha["texto4"]
    ):
        errores.append(
            "falta un criterio de caso negativo "
            "(abstencion, bloqueo o dato invalido)"
        )

    return errores, avisos

def verificar_plan(ficha):
    """Comprueba los hitos, sus horas y la cobertura."""

    errores = []

    hitos = ficha["hitos"]
    ids_ca = {c["id"] for c in ficha["criterios"]}
    existentes = set(ficha["rf"]) | set(ficha["rnf"])

    escritos = len(
        re.findall(r"(?m)^- H\d", ficha["texto5"])
    )

    if escritos != len(hitos):
        errores.append(
            "hay hitos que no siguen el formato "
            "'- H1 (3 h): ... Cubre: ... Se comprueba con: ...'"
        )

    if not MIN_HITOS <= len(hitos) <= MAX_HITOS:
        errores.append(
            f"hay {len(hitos)} hitos y se piden entre "
            f"{MIN_HITOS} y {MAX_HITOS}"
        )

    disponibles = ficha["disponibles"]
    margen = ficha["margen"]

    if disponibles is None or margen is None:
        errores.append(
            "faltan las lineas 'Horas disponibles:' "
            "y 'Margen de imprevistos:'"
        )

    else:
        tope = disponibles - margen
        total = sum(h["horas"] for h in hitos)

        if margen < 0 or disponibles <= margen:
            errores.append(
                "las horas disponibles y el margen no son coherentes"
            )

        if total > tope:
            errores.append(
                f"los hitos suman {total:.1f} h "
                f"y el tope es {tope:.1f} h"
            )

    cubiertos = set()
    probados = set()

    for hito in hitos:

        if not hito["cubre"]:
            errores.append(
                f"{hito['id']} no indica que cubre"
            )

        if not hito["criterios"]:
            errores.append(
                f"{hito['id']} no tiene criterio de aceptacion"
            )

        for rid in hito["cubre"]:
            if rid not in existentes:
                errores.append(
                    f"{hito['id']} cubre {rid}, que no existe"
                )

        for cid in hito["criterios"]:
            if cid not in ids_ca:
                errores.append(
                    f"{hito['id']} usa {cid}, que no existe"
                )

        cubiertos.update(hito["cubre"])
        probados.update(hito["criterios"])

    # Todos los requisitos imprescindibles deben aparecer en un hito.
    for rid in ficha["cajones"]["Imprescindible"]:
        if rid not in cubiertos:
            errores.append(
                f"{rid} imprescindible sin hito que lo cubra"
            )

    # Todos los criterios deben comprobarse en algún hito.
    for cid in sorted(ids_ca - probados):
        errores.append(
            f"{cid} no lo comprueba ningun hito"
        )

    # El último hito debe reservar tiempo para cierre y defensa.
    if hitos and not re.search(
        r"(?i)pruebas.*documentaci[oó]n.*defensa",
        hitos[-1]["texto"]
    ):
        errores.append(
            "el ultimo hito debe reservar tiempo para "
            "pruebas, documentacion y defensa"
        )

    # Comprobación de los entregables previstos.
    if not any("FastAPI" in h["texto"] for h in hitos):
        errores.append(
            "falta un hito para el servicio FastAPI"
        )

    if not any("Docker" in h["texto"] for h in hitos):
        errores.append(
            "falta un hito para el contenedor Docker"
        )

    return errores

def verificar_revision(ruta=REVISION):
    """Comprueba que exista el registro de revisión cruzada."""

    if not ruta.exists():
        return [
            f"falta {ruta}: registra la revision cruzada"
        ]

    texto = ruta.read_text(encoding="utf-8")

    hallazgos = re.findall(
        r"(?m)^- Hallazgo \d+(?: \([^)]*\))?: .+$",
        texto
    )

    decisiones = re.findall(
        r"(?m)^  Decisión: (?:aceptado|rechazado|aplazado)\b",
        texto
    )

    errores = []

    if len(hallazgos) < 2:
        errores.append(
            f"hay {len(hallazgos)} hallazgos y se piden 2"
        )

    if len(decisiones) != len(hallazgos):
        errores.append(
            "cada hallazgo necesita su linea 'Decisión:'"
        )

    if not re.search(
        r"(?m)^Revisor:\s*\S+",
        texto
    ):
        errores.append("falta identificar al revisor")

    if not re.search(
        r"(?m)^Fecha:\s*\d{4}-\d{2}-\d{2}$",
        texto
    ):
        errores.append(
            "falta la fecha con formato AAAA-MM-DD"
        )

    return errores

def main():

    if not RUTA.exists():
        raise SystemExit(
            f"No existe {RUTA}. Ejecuta desde la raiz."
        )

    texto = RUTA.read_text(encoding="utf-8")

    errores = verificar_base(texto)
    avisos = []

    if not errores:

        ficha = cargar()

        errores += verificar_pendientes(ficha)

        if not errores:

            e, avisos = verificar_criterios(ficha)
            errores += e

            errores += verificar_plan(ficha)

        if not errores:
            errores += verificar_revision()

    for aviso in avisos:
        print("AVISO:", aviso)

    for error in errores:
        print("ERROR:", error)

    if errores:
        print(
            f"\n{len(errores)} problema(s) por resolver"
        )
        raise SystemExit(1)

    print(
        "Ficha verificada: las cinco secciones son coherentes"
    )

if __name__ == "__main__":
    main()