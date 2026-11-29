"""Verificación previa al Gate 2; nunca muestra valores de secretos."""
import os
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAQUETES = ["langchain-core", "langchain-chroma", "langchain-google-genai", "langgraph", "python-dotenv", "pytest"]
problemas = []
print("Python:", sys.version.split()[0])
if sys.version_info < (3, 10):
    problemas.append("Python 3.10 o superior")
for paquete in PAQUETES:
    try:
        print(f"{paquete}: {version(paquete)}")
    except PackageNotFoundError:
        print(f"{paquete}: FALTA")
        problemas.append(f"instalar {paquete}")
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
print("GEMINI_API_KEY:", "definida" if os.getenv("GEMINI_API_KEY") else "no definida")
if not os.getenv("GEMINI_API_KEY"):
    problemas.append("definir GEMINI_API_KEY en .env para consulta real")
indice = ROOT / "vectorstore_nurseflow" / "chroma.sqlite3"
print("Índice persistido:", "presente" if indice.exists() else "pendiente de crear")
print("No se imprime ni se valida el contenido de la clave.")
if problemas:
    print("Pendiente:", "; ".join(problemas))
    sys.exit(1)
print("Entorno listo para la consulta real.")