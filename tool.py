from google.genai import types
from config import client, GEMINI_MODEL, get_store_name

STORE_NAME = get_store_name()


def buscar_incidentes(consulta: str) -> str:
    """Busca en la base de conocimiento de incidentes historicos.

    Usa esta herramienta para encontrar informacion sobre incidentes pasados,
    postmortems, causas raiz, acciones de remediacion y lecciones aprendidas.
    Recibe una consulta en lenguaje natural y devuelve informacion relevante
    de los documentos ingestados.

    Args:
        consulta: Pregunta o descripcion del incidente a buscar.
    """
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=consulta,
        config=types.GenerateContentConfig(
            system_instruction=(
                "Eres un asistente de busqueda. Responde SOLO con la informacion "
                "encontrada en los documentos. Incluye detalles especificos: "
                "que ocurrio, causa raiz, como se resolvio y lecciones aprendidas."
            ),
            tools=[
                types.Tool(
                    file_search=types.FileSearch(
                        file_search_store_names=[STORE_NAME]
                    )
                )
            ],
        ),
    )

    result = response.text or "No se encontro informacion relevante."

    if response.candidates and response.candidates[0].grounding_metadata:
        metadata = response.candidates[0].grounding_metadata
        if hasattr(metadata, "grounding_chunks") and metadata.grounding_chunks:
            sources = []
            for chunk in metadata.grounding_chunks:
                if hasattr(chunk, "retrieved_context"):
                    title = getattr(chunk.retrieved_context, "title", None)
                    if title:
                        sources.append(title)
            if sources:
                result += "\n\nFuentes: " + ", ".join(set(sources))

    return result
