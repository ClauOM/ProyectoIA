"""Resumen legible de cobertura de la ficha para una persona revisora."""
from ficha_datos import RUTA, cargar

def resumen(ficha):
    ids_ca = {c["id"] for c in ficha["criterios"]}
    cubiertos = {rid for c in ficha["criterios"] for rid in c["cubre"]}
    exigidos = ficha["cajones"]["Imprescindible"] + list(ficha["rnf"])
    ids_hitos = {rid for h in ficha["hitos"] for rid in h["cubre"]}
    probados = {cid for h in ficha["hitos"] for cid in h["criterios"]}
    total = sum(h["horas"] for h in ficha["hitos"])
    tope = None if ficha["disponibles"] is None or ficha["margen"] is None else ficha["disponibles"] - ficha["margen"]
    lista = lambda valores: ", ".join(sorted(valores)) if valores else "ninguno"
    print(f"RF: {len(ficha['rf'])} | RNF: {len(ficha['rnf'])}")
    print("Alcance: " + ", ".join(f"{k.lower()} {len(v)}" for k, v in ficha["cajones"].items()))
    print(f"Criterios de aceptacion: {len(ficha['criterios'])}")
    print("Imprescindibles y RNF sin criterio:", lista(set(exigidos) - cubiertos))
    if tope is None:
        print(f"Hitos: {len(ficha['hitos'])} | Horas planificadas: {total:.1f} h")
    else:
        print(f"Hitos: {len(ficha['hitos'])} | Horas planificadas: {total:.1f} h de {tope:.1f} h posibles ({ficha['disponibles']:.1f} h menos {ficha['margen']:.1f} h de margen)")
    print("Criterios que ningun hito comprueba:", lista(ids_ca - probados))
    print("Hitos sin criterio:", lista(h["id"] for h in ficha["hitos"] if not h["criterios"]))

if __name__ == "__main__":
    if not RUTA.exists():
        raise SystemExit(f"No existe {RUTA}. Ejecuta desde la raiz.")
    resumen(cargar())