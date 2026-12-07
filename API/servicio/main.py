import logging
import os
from functools import lru_cache

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, status

from API.servicio.esquemas import (
    Consulta,
    Respuesta,
    EstadoServicio
)
from API.servicio.errores import registrar

# Cargar variables definidas en .env
load_dotenv()

logger = logging.getLogger("nurseflow.api")

app = FastAPI(
    title="NurseFlow API",
    description=(
        "API para consultar protocolos y documentos de enfermería "
        "mediante recuperación aumentada (RAG). "
        "NurseFlow es una herramienta de apoyo documental y no "
        "reemplaza el juicio profesional."
    ),
    version="1.0.0"
)

# Registrar los manejadores personalizados de errores
registrar(app)

@lru_cache(maxsize=1)
def obtener_vectorstore():
    """
    Carga el índice Chroma persistido de NurseFlow.

    Se carga una sola vez durante la ejecución del servidor.
    No vuelve a indexar el corpus en cada consulta.
    """

    from src.rag_indexer import cargar_vectorstore

    raiz_proyecto = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )

    ruta_indice = os.path.join(
        raiz_proyecto,
        "vectorstore_nurseflow"
    )

    if not os.path.isdir(ruta_indice):
        raise RuntimeError(
            "No se encontró el índice vectorial de NurseFlow."
        )

    return cargar_vectorstore(ruta_indice)


def ejecutar_consulta_api(pregunta: str) -> Respuesta:
    """Ejecuta una consulta RAG y conserva sus fuentes y estado."""

    try:
        from src.logs_rag import ejecutar_consulta

        vectorstore = obtener_vectorstore()

        resultado = ejecutar_consulta(
            vectorstore,
            pregunta
        )

        # Recuperar respuesta y fuentes estructuradas
        respuesta_final = resultado.get("respuesta", "").strip()
        fuentes = resultado.get("fuentes", [])
        estado = resultado.get("estado", "abstencion")

        if not respuesta_final:
            raise RuntimeError("El RAG devolvió una respuesta vacía.")

        return Respuesta(
            respuesta=respuesta_final,
            fuentes=fuentes,
            estado=estado
        )

    except Exception as exc:
        logger.exception("ERROR REAL AL EJECUTAR NURSEFlow RAG")

        raise HTTPException(
            status_code=503,
            detail=f"Error interno: {type(exc).__name__}"
        )


@app.get(
    "/bienvenido",
    response_model=EstadoServicio,
    tags=["Inicio"]
)
def bienvenido():
    """Comprueba que la API está respondiendo."""

    return EstadoServicio(
        servicio="NurseFlow API",
        estado="disponible",
        descripcion=(
            "API de consulta documental de protocolos de enfermería."
        )
    )

@app.get(
    "/search",
    response_model=Respuesta,
    tags=["Consultas"]
)
def buscar(
    q: str = Query(
        ...,
        min_length=3,
        max_length=500,
        description="Pregunta sobre protocolos de enfermería"
    )
):
    """Realiza una consulta RAG mediante un parámetro de búsqueda."""

    return ejecutar_consulta_api(q)

@app.get(
    "/busqueda/{termino}",
    response_model=Respuesta,
    tags=["Consultas"]
)
def busqueda_por_termino(
    termino: str
):
    """Permite consultar NurseFlow mediante un término en la URL."""

    if len(termino.strip()) < 3:
        raise HTTPException(
            status_code=422,
            detail="El término debe contener al menos 3 caracteres."
        )

    if len(termino) > 500:
        raise HTTPException(
            status_code=422,
            detail="El término no puede superar los 500 caracteres."
        )

    return ejecutar_consulta_api(termino)

@app.post(
    "/consultas_v1",
    response_model=Respuesta,
    tags=["Consultas"],
    status_code=status.HTTP_200_OK
)
def consultas_v1(consulta: Consulta):
    """
    Primera versión del endpoint de consulta.

    Recibe una pregunta validada mediante el esquema Consulta.
    """

    return ejecutar_consulta_api(
        consulta.pregunta
    )

@app.post(
    "/consultas_v2",
    response_model=Respuesta,
    tags=["Consultas"],
    status_code=status.HTTP_200_OK
)
def consultas_v2(consulta: Consulta):
    """
    Segunda versión del endpoint de consulta.

    Mantiene el mismo núcleo RAG y el mismo esquema de validación.
    """

    return ejecutar_consulta_api(
        consulta.pregunta
    )

@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["Consultas"],
    status_code=status.HTTP_200_OK
)
def consultas(consulta: Consulta):
    """Endpoint principal recomendado para las consultas de NurseFlow."""

    return ejecutar_consulta_api(
        consulta.pregunta
    )