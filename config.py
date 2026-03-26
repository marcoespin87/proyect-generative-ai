import os
from google import genai

GOOGLE_API_KEY = ""
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

GEMINI_MODEL = "gemini-3.1-pro-preview"
AGENT_MODEL = "google_genai:gemini-3.1-pro-preview"
STORE_DISPLAY_NAME = "incidentes-historicos-poc"

client = genai.Client(api_key=GOOGLE_API_KEY)


def get_store_name() -> str:
    for store in client.file_search_stores.list():
        if store.display_name == STORE_DISPLAY_NAME:
            return store.name
    raise RuntimeError(
        f"No se encontro el store '{STORE_DISPLAY_NAME}'. "
        "Ejecuta primero el notebook rag.ipynb para ingestar los PDFs."
    )
