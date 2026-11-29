
import contextvars
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
import sys
import uuid

from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI

from rag_indexer import cargar_vectorstore, formatear_contexto
from registro_prompts import RegistroDePrompts


# ==================================================
# CONTEXTO DE TRAZABILIDAD
# ==================================================

trace_id_var = contextvars.ContextVar(
    "trace_id",
    default=None
)


# ==================================================
# FORMATO JSON DE LOS REGISTROS
# ==================================================

class JsonFormatter(logging.Formatter):

    def format(self, record):

        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "msg": record.getMessage(),
            "sistema": "NurseFlow",
            "trace_id": trace_id_var.get()
        }

        if hasattr(record, "extra_data"):
            payload.update(record.extra_data)

        return json.dumps(payload, ensure_ascii=False)


# ==================================================
# CONFIGURACION DEL LOGGER
# ==================================================

logger = logging.getLogger("nurseflow_rag_pipeline")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())

archivo_handler = RotatingFileHandler(
    "nurseflow_rag_logs.jsonl",
    encoding="utf-8",
    maxBytes=5_000_000,
    backupCount=3
)

archivo_handler.setFormatter(JsonFormatter())

logger.handlers = [handler, archivo_handler]
logger.propagate = False


# ==================================================
# GENERAR HUELLA DIGITAL
# ==================================================

def generar_huella(texto: str) -> str:

    return hashlib.sha256(
        texto.encode("utf-8")
    ).hexdigest()[:12]


# ==================================================
# OBTENER PROMPT ACTIVO
# ==================================================

def obtener_prompt_activo():

    registro = RegistroDePrompts()

    version = registro.version_activa(
        "prompt_nurseflow"
    )

    if version is None:

        raise RuntimeError(
            "NurseFlow no puede iniciar la consulta: "
            "no existe una versión activa del prompt."
        )

    # Verificar integridad del texto registrado
    huella_calculada = generar_huella(
        version["texto"]
    )

    if huella_calculada != version["huella"]:

        raise RuntimeError(
            "La huella digital del prompt no coincide. "
            "Se detiene la consulta por seguridad."
        )

    return version


# ==================================================
# HANDLER DE TRAZABILIDAD
# ==================================================

class HandlerDeTrazabilidad(BaseCallbackHandler):

    # Inicio de la cadena principal
    def on_chain_start(
        self,
        serialized,
        inputs,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        if parent_run_id is None:

            logger.info(
                "inicio_cadena_nurseflow",
                extra={
                    "extra_data": {
                        "root_run_id": str(run_id)
                    }
                }
            )

    # Inicio de búsqueda de protocolos
    def on_retriever_start(
        self,
        serialized,
        query,
        *,
        run_id,
        parent_run_id=None,
        metadata=None,
        **kwargs
    ):

        logger.info(
            "inicio_busqueda_protocolos",
            extra={
                "extra_data": {
                    "run_id": str(run_id),
                    "parent_run_id": str(parent_run_id),
                    "query_len": len(query),
                    "query_hash": generar_huella(query),
                    "meta_trace": (metadata or {}).get("trace_id")
                }
            }
        )

    # Finalización de búsqueda de protocolos
    def on_retriever_end(
        self,
        documents,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        docs_huellas = [
            generar_huella(d.page_content)
            for d in documents
        ]

        areas_clinicas = [
            d.metadata.get("area", "No especificada")
            for d in documents
        ]

        logger.info(
            "fin_busqueda_protocolos",
            extra={
                "extra_data": {
                    "n_documents": len(documents),
                    "huellas_docs": docs_huellas,
                    "areas_clinicas": areas_clinicas
                }
            }
        )

    # Inicio de generación de respuesta
    def on_chat_model_start(
        self,
        serialized,
        messages,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        logger.info(
            "inicio_generacion_respuesta",
            extra={
                "extra_data": {
                    "run_id": str(run_id),
                    "parent_run_id": str(parent_run_id),
                    "n_prompts": len(messages)
                }
            }
        )

    # Finalización de generación
    def on_llm_end(
        self,
        response,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        texto_salida = response.generations[0][0].text

        logger.info(
            "fin_generacion_respuesta",
            extra={
                "extra_data": {
                    "chars_respuesta": len(texto_salida),
                    "respuesta_hash": generar_huella(texto_salida)
                }
            }
        )


# ==================================================
# EJECUCION DE CONSULTA RAG
# ==================================================

def ejecutar_consulta(vectorstore, pregunta: str, k: int = 3):

    token = trace_id_var.set(
        f"nurseflow-{uuid.uuid4().hex[:8]}"
    )

    try:

        # ------------------------------------------
        # 1. RECUPERAR PROMPT APROBADO Y ACTIVO
        # ------------------------------------------

        version_prompt = obtener_prompt_activo()

        texto_prompt = version_prompt["texto"]

        logger.info(
            "uso_prompt_activo",
            extra={
                "extra_data": {
                    "nombre_prompt": version_prompt["nombre"],
                    "numero_version": version_prompt["numero_version"],
                    "huella_prompt": version_prompt["huella"],
                    "estado_prompt": version_prompt["estado"],
                    "autor_prompt": version_prompt["autor"]
                }
            }
        )

        print("\n===== PROMPT ACTIVO NURSEFLOW =====")

        print(
            "Versión:",
            version_prompt["numero_version"]
        )

        print(
            "Huella:",
            version_prompt["huella"]
        )

        # ------------------------------------------
        # 2. CREAR RETRIEVER
        # ------------------------------------------

        retriever = vectorstore.as_retriever(
            search_kwargs={"k": k}
        )

        # ------------------------------------------
        # 3. CONSTRUIR PROMPT DINAMICO
        # ------------------------------------------

        prompt = ChatPromptTemplate.from_messages([

            (
                "system",
                texto_prompt
            ),

            (
                "human",
                "Contexto:\n{contexto}\n\nPregunta: {pregunta}"
            )

        ])

        # ------------------------------------------
        # 4. INSTANCIAR GEMINI
        # ------------------------------------------

        modelo = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite"
        )

        # ------------------------------------------
        # 5. FORMATEAR CONTEXTO RECUPERADO
        # ------------------------------------------

        runnable_contexto = RunnableLambda(
            lambda chunks: formatear_contexto(chunks)[0]
        )

        # ------------------------------------------
        # 6. CONSTRUIR CADENA RAG
        # ------------------------------------------

        cadena = (

            {
                "contexto": retriever | runnable_contexto,
                "pregunta": RunnablePassthrough()
            }

            | prompt
            | modelo
            | StrOutputParser()

        )

        # ------------------------------------------
        # 7. ACTIVAR TRAZABILIDAD
        # ------------------------------------------

        handler = HandlerDeTrazabilidad()

        # ------------------------------------------
        # 8. EJECUTAR CONSULTA
        # ------------------------------------------

        resultado = cadena.invoke(

            pregunta,

            config={

                "callbacks": [handler],

                "metadata": {

                    "trace_id": trace_id_var.get(),

                    "prompt_version": version_prompt["numero_version"],

                    "prompt_huella": version_prompt["huella"]

                }

            }

        )

        # ------------------------------------------
        # 9. REGISTRAR RESULTADO
        # ------------------------------------------

        print("\n**** RESPUESTA NURSE FLOW ****")

        print(resultado)

        logger.info(
            "consulta_completada",
            extra={
                "extra_data": {
                    "prompt_version": version_prompt["numero_version"],
                    "prompt_huella": version_prompt["huella"],
                    "respuesta_hash": generar_huella(resultado)
                }
            }
        )

        return resultado

    except Exception as error:

        logger.error(
            "consulta_fallida",
            extra={
                "extra_data": {
                    "tipo_error": type(error).__name__,
                    "motivo": str(error)
                }
            }
        )

        raise

    finally:

        trace_id_var.reset(token)


# ==================================================
# EJECUCION PRINCIPAL
# ==================================================

if __name__ == "__main__":

    # Carpeta principal del proyecto
    CARPETA_PROYECTO = Path(__file__).resolve().parent.parent

    # Base de datos vectorial
    CARPETA_DB = CARPETA_PROYECTO / "vectorstore_nurseflow"

    # Cantidad de fragmentos recuperados
    K = 3

    print("\n========== NURSE FLOW ==========")

    print("\nCargando base vectorial...")

    vs = cargar_vectorstore(str(CARPETA_DB))

    # CONSULTAS DE EJEMPLO

    # Control de signos vitales
    pregunta = (
        "¿Cuáles son los valores normales "
        "de los signos vitales en adultos?"
    )

    # Lesiones por presión
    # pregunta = "¿Qué evalúa la escala de Braden?"

    # Prevención de LPP
    # pregunta = "¿Qué medidas se utilizan para prevenir lesiones por presión?"

    # Manejo de heridas
    # pregunta = "¿Qué características debo evaluar en una herida?"

    # Signos de infección
    # pregunta = "¿Cuáles son los signos de infección de una herida?"

    print("\nEjecutando consulta RAG...")

    ejecutar_consulta(
        vs,
        pregunta,
        K
    )

    print("\n========== FIN NURSE FLOW ==========")
