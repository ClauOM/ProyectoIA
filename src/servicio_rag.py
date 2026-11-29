"""Punto de entrada CLI de NurseFlow: carga índice persistido y responde con Gemini."""
from pathlib import Path
import sys

from dotenv import load_dotenv

try:
    from rag_indexer import indexar_corpus
    from logs_rag import ejecutar_consulta
except ImportError:
    from .rag_indexer import indexar_corpus
    from .logs_rag import ejecutar_consulta


def preparar_indice():
    root = Path(__file__).resolve().parent.parent
    corpus_path = root / "manual_de_usuario.txt"
    index_path = root / "vectorstore_nurseflow"
    if not corpus_path.is_file():
        raise FileNotFoundError(f"No se encontró el corpus: {corpus_path.name}")
    contenido = corpus_path.read_text(encoding="utf-8").strip()
    if not contenido:
        raise ValueError("El corpus está vacío; no se puede indexar.")

    from langchain_core.documents import Document
    documento = Document(page_content=contenido, metadata={
        "fuente": corpus_path.name, "sistema": "NurseFlow", "area": "Enfermería"
    })
    return indexar_corpus([documento], str(index_path), chunk_size=250, chunk_overlap=35, es_documento=True)


def main():
    load_dotenv()
    try:
        root = Path(__file__).resolve().parent.parent
        index_path = root / "vectorstore_nurseflow"

        vectorstore = preparar_indice()
        print("NurseFlow · Consulta de protocolos (no reemplaza juicio profesional).")
        pregunta = " ".join(sys.argv[1:]).strip() or input("Consulta: ").strip()
        if not pregunta:
            raise ValueError("Debes ingresar una consulta.")
        ejecutar_consulta(vectorstore, pregunta)
    except Exception as exc:

        print(f"No se pudo completar la consulta ({type(exc).__name__}). Revisa la configuración y los logs técnicos.", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()