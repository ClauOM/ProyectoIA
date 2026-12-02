"""Lectura y extracción de datos de docs/ficha_diseno_funcional.md."""
from pathlib import Path
import re

RUTA = Path("docs/ficha_diseno_funcional.md")
PATRON_RF = re.compile(r"(?m)^- (RF-\d{2}):\s*(.+)$")
PATRON_RNF = re.compile(r"(?m)^- (RNF-\d{2}):\s*(.+)$")
PATRON_CA = re.compile(r"(?m)^- (CA-\d{2}) \((RF-\d{2}|RNF-\d{2})\):\s*(.+)$")
PATRON_HITO = re.compile(
    r"(?m)^- (H\d+) \((\d+(?:\.\d+)?) h\):\s*(.+?)\s+Cubre:\s*([A-Z0-9, -]+)\.\s*Se comprueba con:\s*([A-Z0-9, -]+)\.$"
)

def secciones(texto):
    coincidencias = list(re.finditer(r"(?m)^## ([1-5])\.\s+.*$", texto))
    resultado = {}
    for i, match in enumerate(coincidencias):
        fin = coincidencias[i + 1].start() if i + 1 < len(coincidencias) else len(texto)
        resultado[int(match.group(1))] = texto[match.start():fin]
    return resultado

def lista_ids(texto):
    return re.findall(r"(?:RF|RNF|CA)-\d{2}", texto)

def cargar(ruta=RUTA):
    texto = Path(ruta).read_text(encoding="utf-8")
    sec = secciones(texto)
    for n in range(1, 6):
        if n not in sec:
            raise ValueError(f"Falta la sección ## {n}.")
    rf = dict(PATRON_RF.findall(sec[2]))
    rnf = dict(PATRON_RNF.findall(sec[2]))

    cajones = {}
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{re.escape(nombre)}:[ \t]*(.*)$", sec[2])
        cajones[nombre] = lista_ids(m.group(1)) if m else []

    criterios = [
        {"id": m.group(1), "cubre": [m.group(2)], "texto": m.group(3).strip()}
        for m in PATRON_CA.finditer(sec[4])
    ]

    hitos = []
    for m in PATRON_HITO.finditer(sec[5]):
        hitos.append({
            "id": m.group(1), "horas": float(m.group(2)), "texto": m.group(3).strip(),
            "cubre": lista_ids(m.group(4)), "criterios": lista_ids(m.group(5))
        })

    def horas(etiqueta):
        m = re.search(rf"(?m)^{re.escape(etiqueta)}:\s*(\d+(?:\.\d+)?)\s*h\s*$", sec[5])
        return float(m.group(1)) if m else None

    return {
        "texto": texto, "secciones": sec,
        "texto1": sec[1], "texto2": sec[2], "texto3": sec[3],
        "texto4": sec[4], "texto5": sec[5],
        "rf": rf, "rnf": rnf, "cajones": cajones,
        "criterios": criterios, "hitos": hitos,
        "disponibles": horas("Horas disponibles"),
        "margen": horas("Margen de imprevistos"),
    }

if __name__ == "__main__":
    datos = cargar()
    print(f"RF: {len(datos['rf'])} | RNF: {len(datos['rnf'])}")