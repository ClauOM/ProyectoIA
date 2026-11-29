
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

from registro_prompts import (
    RegistroDePrompts,
    diff_prompts
)


# ==================================================
# CONECTAR CON EL REGISTRO DE PROMPTS
# ==================================================

registro = RegistroDePrompts()


# ==================================================
# ESTADO DEL DESPLIEGUE
# ==================================================

class EstadoDespliegue(TypedDict):

    huella_nueva: str
    aprobado: bool
    responsable: str


# ==================================================
# NODO 1: PROPONER NUEVA VERSION
# ==================================================

def proponer(estado: EstadoDespliegue):

    propuesta = registro.obtener_por_huella(
        estado["huella_nueva"]
    )

    if propuesta is None:
        raise ValueError("No se encontró la versión propuesta.")

    print("\n===== PROPUESTA DE NUEVA VERSION =====")

    print("Sistema: NurseFlow")
    print("Versión:", propuesta["numero_version"])
    print("Huella:", propuesta["huella"])
    print("Estado:", propuesta["estado"])
    print("Autor:", propuesta["autor"])
    print("Nota:", propuesta["nota"])

    # Obtener versión actualmente activa
    anterior = registro.version_activa(
        propuesta["nombre"]
    )

    if anterior:

        print("\n===== DIFERENCIAS DEL PROMPT =====")

        for linea in diff_prompts(
            anterior["texto"],
            propuesta["texto"]
        ):
            print(linea)

    return {}


# ==================================================
# NODO 2: SUPERVISION HUMANA
# ==================================================

def supervisar(estado: EstadoDespliegue):

    decision = interrupt({

        "motivo": (
            "Se requiere aprobación humana antes de activar "
            "una nueva versión del prompt clínico de NurseFlow."
        ),

        "huella_propuesta": estado["huella_nueva"],

        "responsable": estado["responsable"]

    })

    return {
        "aprobado": decision
    }


# ==================================================
# NODO 3: APLICAR O RECHAZAR
# ==================================================

def aplicar(estado: EstadoDespliegue):

    huella = estado["huella_nueva"]

    responsable = estado["responsable"]

    if estado["aprobado"]:

        version = registro.activar_version(
            huella,
            responsable
        )

        print("\n===== VERSION APROBADA =====")

        print("Versión:", version["numero_version"])
        print("Huella:", version["huella"])
        print("Estado:", version["estado"])
        print("Aprobada por:", version["aprobado_por"])

        print(
            "\nLa nueva versión puede utilizarse "
            "en el siguiente paso de despliegue."
        )

    else:

        version = registro.rechazar_version(
            huella,
            responsable
        )

        print("\n===== VERSION RECHAZADA =====")

        print("Versión:", version["numero_version"])
        print("Huella:", version["huella"])
        print("Estado:", version["estado"])

        print(
            "\nSe conserva la versión anterior "
            "como versión activa."
        )

    return {}


# ==================================================
# CONSTRUIR EL GRAFO
# ==================================================

grafo = StateGraph(EstadoDespliegue)

grafo.add_node("proponer", proponer)

grafo.add_node("supervisar", supervisar)

grafo.add_node("aplicar", aplicar)

grafo.add_edge(START, "proponer")

grafo.add_edge("proponer", "supervisar")

grafo.add_edge("supervisar", "aplicar")

grafo.add_edge("aplicar", END)


# ==================================================
# COMPILAR CON MEMORIA
# ==================================================

app_despliegue = grafo.compile(
    checkpointer=InMemorySaver()
)


# ==================================================
# BUSCAR VERSION PENDIENTE
# ==================================================

def buscar_version_pendiente():

    pendientes = [

        v for v in registro.versiones

        if (
            v["nombre"] == "prompt_nurseflow"
            and v["estado"] == "pendiente"
        )
    ]

    return pendientes[-1] if pendientes else None


# ==================================================
# EJECUTAR SUPERVISION HUMANA
# ==================================================

if __name__ == "__main__":

    print("\n========== SUPERVISION NURSEFLOW ==========")

    propuesta = buscar_version_pendiente()

    if propuesta is None:

        print("\nNo existen versiones pendientes de aprobación.")

        print("\nVersión actualmente activa:")

        activa = registro.version_activa("prompt_nurseflow")

        if activa:
            print(
                "Versión:",
                activa["numero_version"],
                "| Huella:",
                activa["huella"]
            )

    else:

        print("\nSe encontró una versión pendiente.")

        responsable = input(
            "\nIngrese el nombre del supervisor responsable: "
        ).strip()

        if not responsable:

            raise ValueError(
                "Debe identificar al responsable de la supervisión."
            )

        config = {

            "configurable": {

                "thread_id": (
                    "nurseflow-supervision-"
                    + propuesta["huella"]
                )
            }
        }

        # Solicitar aprobación
        resultado = app_despliegue.invoke(

            {

                "huella_nueva": propuesta["huella"],

                "aprobado": False,

                "responsable": responsable

            },

            config=config
        )

        print("\n===== SOLICITUD DE APROBACION =====")

        snapshot = app_despliegue.get_state(config)

        print(snapshot.interrupts[0].value)

        # Recibir decisión humana
        respuesta = input(
            "\n¿Desea aprobar esta versión? (s/n): "
        ).strip().lower()

        if respuesta not in ("s", "n"):

            raise ValueError(
                "Respuesta inválida. Debe ingresar s o n."
            )

        decision = respuesta == "s"

        # Reanudar el grafo con la decisión
        resultado = app_despliegue.invoke(

            Command(resume=decision),

            config=config
        )

        print("\n===== RESULTADO DEL DESPLIEGUE =====")

        print(resultado)

        print("\n===== ESTADO FINAL DEL HISTORIAL =====")

        for version in registro.versiones:

            if version["nombre"] == "prompt_nurseflow":

                print(
                    "Versión:",
                    version["numero_version"],
                    "| Estado:",
                    version["estado"],
                    "| Huella:",
                    version["huella"]
                )

    print("\n========== FIN SUPERVISION NURSEFLOW ==========")
