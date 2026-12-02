"""Verifica las secciones 1 a 3 de la ficha funcional."""
from pathlib import Path
import re
from ficha_datos import RUTA, cargar

def verificar(texto):
    errores = []
    for n in (1, 2, 3):
        if not re.search(rf"(?m)^## {n}\.\s+", texto):
            errores.append(f"falta la seccion {n}")
    for marca in ("[PENDIENTE", "[COMPLETAR"):
        if marca in texto:
            errores.append(f"la ficha conserva la marca {marca}")
    datos = cargar_desde_texto(texto)
    if not datos["rf"]:
        errores.append("no hay requerimientos funcionales con formato RF-NN")
    if not datos["rnf"]:
        errores.append("no hay requerimientos no funcionales con formato RNF-NN")
    for rid, descripcion in datos["rnf"].items():
        if not re.search(r"\d", descripcion):
            errores.append(f"{rid} no contiene una medida numerica")
    asignados = sum(datos["cajones"].values(), [])
    todos = set(datos["rf"]) | set(datos["rnf"])
    if set(asignados) != todos:
        errores.append("cada requerimiento debe estar clasificado en un solo cajon de alcance")
    if len(asignados) != len(set(asignados)):
        errores.append("hay requerimientos repetidos entre cajones de alcance")
    if not datos["cajones"]["Imprescindible"]:
        errores.append("no hay requerimientos imprescindibles")
    if "docs/diagrama_arquitectura.png" not in texto:
        errores.append("la seccion 3 debe indicar docs/diagrama_arquitectura.png")
    elif not Path("docs/diagrama_arquitectura.png").is_file():
        errores.append("falta docs/diagrama_arquitectura.png en el repositorio")
    return errores

def cargar_desde_texto(texto):
    import tempfile
    from ficha_datos import secciones, PATRON_RF, PATRON_RNF, lista_ids
    sec = secciones(texto)
    sec2 = sec.get(2, "")
    rf = dict(PATRON_RF.findall(sec2))
    rnf = dict(PATRON_RNF.findall(sec2))
    cajones = {}
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{re.escape(nombre)}:[ \t]*(.*)$", sec2)
        cajones[nombre] = lista_ids(m.group(1)) if m else []
    return {"rf": rf, "rnf": rnf, "cajones": cajones}

def main():
    if not RUTA.exists():
        raise SystemExit(f"No existe {RUTA}. Ejecuta desde la raiz del repositorio.")
    errores = verificar(RUTA.read_text(encoding="utf-8"))
    if errores:
        for error in errores:
            print("ERROR:", error)
        raise SystemExit(1)
    print("Secciones 1 a 3 verificadas.")

if __name__ == "__main__":
    main()