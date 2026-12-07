from contratos import AIMessage, Document, exigir

# CORPUS DE PRUEBA NURSEFLOW (mock para validar Docker y contratos antes de Chroma/LLM real)
MANUAL_NURSEFLOW = [
    {
        "source": "protocolo_signos_vitales.pdf",
        "palabras": ("signos", "vitales", "presion", "presión", "frecuencia", "temperatura", "saturacion", "saturación", "csv"),
        "page_content": "Evalúa frecuencia cardíaca, frecuencia respiratoria, presión arterial, temperatura y saturación de O2 según periodicidad indicada y registra en ficha clínica.",
    },
    {
        "source": "protocolo_lpp.pdf",
        "palabras": ("lpp", "ulcera", "úlcera", "presion", "presión", "braden", "escara", "cambios posturales"),
        "page_content": "Evalúa riesgo con escala de Braden al ingreso, realiza cambios posturales cada 2 a 4 horas y protege prominencias óseas.",
    },
    {
        "source": "protocolo_heridas.pdf",
        "palabras": ("herida", "heridas", "curacion", "curación", "aposito", "apósito", "suero", "infeccion", "infección"),
        "page_content": "Realiza valoración del lecho y bordes de la herida, limpia con suero fisiológico estéril y selecciona el apósito según exudado y tejido.",
    },
]

SIN_INFORMACION = "No encuentro esa información en los protocolos de NurseFlow."


class SimpleRetriever:
    """Recuperador falso que devuelve objetos Document compatibles con exigir()."""

    def invoke(self, query: str) -> list[Document]:
        consulta = query.lower()
        resultados: list[Document] = []

        for entrada in MANUAL_NURSEFLOW:
            if any(palabra in consulta for palabra in entrada["palabras"]):
                resultados.append(
                    Document(
                        page_content=entrada["page_content"],
                        metadata={"source": entrada["source"]},
                    )
                )

        return resultados


class SimplePromptTemplate:
    """Arma el prompt con el contexto recuperado y la consulta clínica."""

    def format(self, context: str, question: str) -> str:
        return (
            "Responde únicamente con el contexto de los protocolos clínicos entregados. Si no alcanza, indícalo.\n"
            f"Contexto:\n{context}\n"
            f"Pregunta: {question}"
        )


class FakeChatModel:
    """Simula un modelo de lenguaje devolviendo un AIMessage."""

    def invoke(self, prompt: str) -> AIMessage:
        _, _, resto = prompt.partition("Contexto:")
        contexto, _, _ = resto.partition("Pregunta:")
        lineas = [
            ln.strip()[2:]
            for ln in contexto.splitlines()
            if ln.strip().startswith("- ")
        ]
        respuesta = lineas[0] if lineas else SIN_INFORMACION

        return AIMessage(content=respuesta)


def format_docs(docs: list[Document]) -> str:
    """Une el contenido de los Document en viñetas."""
    return "\n".join(f"- {doc.page_content}" for doc in docs)


def parse_output(ai_message: AIMessage, docs: list[Document]) -> tuple[str, list[str]]:
    """Extrae la respuesta final y las fuentes únicas."""
    sources: list[str] = []
    for doc in docs:
        fuente = doc.metadata.get("source")
        if fuente and fuente not in sources:
            sources.append(fuente)

    return ai_message.content, sources


class RAGChain:
    def __init__(
        self,
        retriever: SimpleRetriever | None = None,
        prompt_template: SimplePromptTemplate | None = None,
        llm: FakeChatModel | None = None,
    ) -> None:
        self.retriever = retriever or SimpleRetriever()
        self.prompt_template = prompt_template or SimplePromptTemplate()
        self.llm = llm or FakeChatModel()

    def invoke(self, question: str) -> tuple[str, list[str]]:
        # 1. Retrieve: buscar documentos relevantes y validar contrato
        docs = self.retriever.invoke(question)
        exigir(list[Document], docs, "retriever.invoke")

        # 2. Armado de prompt: formatear documentos e inyectar en plantilla
        context = format_docs(docs)
        prompt = self.prompt_template.format(context=context, question=question)

        # 3. Generación: enviar prompt al modelo simulado y validar contrato
        ai_message = self.llm.invoke(prompt)
        exigir(AIMessage, ai_message, "llm.invoke")

        # 4. Parseo: devolver respuesta y fuentes
        return parse_output(ai_message, docs)


chain = RAGChain()