from pydantic import BaseModel, Field, ConfigDict

class Consulta(BaseModel):
    """Pregunta enviada a la API de NurseFlow."""

    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        description="Pregunta en lenguaje natural sobre protocolos de enfermería",
        examples=[
            "¿Qué indica el protocolo sobre los signos vitales en adultos?"
        ],
        min_length=3,
        max_length=500
    )

class Respuesta(BaseModel):
    """Respuesta generada por el sistema RAG."""

    respuesta: str = Field(
        description="Respuesta basada en el contexto recuperado o abstención"
    )
    fuentes: list[str] = Field(
        default_factory=list,
        description="Documentos utilizados como fuentes"
    )
    estado: str = Field(
        description="Estado de la consulta realizada por NurseFlow"
    )

class EstadoServicio(BaseModel):
    """Estado general de disponibilidad de la API."""

    servicio: str
    estado: str
    descripcion: str