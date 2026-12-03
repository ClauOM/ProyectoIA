import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("nurseflow.api")

CODIGOS = {
    400: "solicitud_invalida",
    404: "recurso_no_encontrado",
    405: "metodo_no_permitido",
    422: "error_de_validacion",
    500: "error_interno",
    503: "servicio_no_disponible"
}

def error(estado: int, codigo: str, mensaje: str, **extra):
    """Construye una respuesta de error uniforme."""

    contenido = {
        "error": codigo,
        "mensaje": mensaje
    }

    contenido.update(extra)

    return JSONResponse(
        status_code=estado,
        content=contenido
    )

async def error_http(
    request: Request,
    exc: StarletteHTTPException
):
    """Maneja errores HTTP como 404 y 405."""

    codigo = CODIGOS.get(
        exc.status_code,
        "error_http"
    )

    mensajes = {
        404: "El recurso solicitado no existe.",
        405: "El método HTTP no está permitido para esta ruta."
    }

    mensaje = mensajes.get(
        exc.status_code,
        "No fue posible procesar la solicitud."
    )

    return error(
        exc.status_code,
        codigo,
        mensaje
    )

async def entrada_invalida(
    request: Request,
    exc: RequestValidationError
):
    """
    Maneja errores de validación 422.

    No registra ni devuelve el contenido enviado por el usuario.
    """

    campos = []

    for detalle in exc.errors():
        ubicacion = detalle.get("loc", [])

        campos.append({
            "campo": ".".join(str(x) for x in ubicacion),
            "problema": detalle.get(
                "msg",
                "Valor inválido"
            )
        })

    return error(
        422,
        "error_de_validacion",
        "Los datos enviados no cumplen con el formato requerido.",
        campos=campos
    )

async def error_interno(
    request: Request,
    exc: Exception
):
    """Registra información técnica sin exponer detalles internos."""

    logger.error(
        "Error interno | metodo=%s | ruta=%s | tipo=%s",
        request.method,
        request.url.path,
        type(exc).__name__
    )

    return error(
        500,
        "error_interno",
        "Ocurrió un error interno. Intenta nuevamente más tarde."
    )

def registrar(app: FastAPI):
    """Registra los manejadores de errores de la aplicación."""

    app.add_exception_handler(
        StarletteHTTPException,
        error_http
    )

    app.add_exception_handler(
        RequestValidationError,
        entrada_invalida
    )

    app.add_exception_handler(
        Exception,
        error_interno
    )