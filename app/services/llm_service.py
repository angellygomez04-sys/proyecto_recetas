"""
services/llm_service.py — Integración con OpenRouter para generación de recetas.

IMPORTANTE: Este servicio NO es un chatbot.
El LLM recibe un inventario estructurado y SIEMPRE debe devolver un JSON
con el esquema exacto definido en RecetaGenerada. Cualquier respuesta
fuera de ese formato es capturada y tratada como error controlado.
"""
import json
import re
import logging
from typing import List, Dict, Any

import httpx

from app.config import get_settings
from app.schemas.receta import RecetaGenerada

logger = logging.getLogger(__name__)
settings = get_settings()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def construir_prompt(ingredientes: List[Dict[str, Any]]) -> str:
    """
    Construye el prompt del sistema que instruye al LLM a devolver
    exclusivamente un JSON estructurado. No existe diálogo libre.

    Args:
        ingredientes: Lista de dicts con keys: nombre, cantidad, unidad.

    Returns:
        Prompt completo listo para enviar al LLM.
    """
    if not ingredientes:
        raise ValueError("La lista de ingredientes no puede estar vacía para generar un prompt.")

    # Formateamos el inventario como texto legible
    inventario_texto = "\n".join(
        f"- {ing['nombre']}: {ing['cantidad']} {ing['unidad']}"
        for ing in ingredientes
    )

    prompt = f"""Eres un chef experto. Tu única función es generar una receta en formato JSON.
No saludes, no expliques, no agregues texto fuera del JSON.

INVENTARIO DISPONIBLE:
{inventario_texto}

Responde ÚNICAMENTE con un objeto JSON válido que siga este esquema exacto:
{{
  "nombre_plato": "string",
  "ingredientes": [
    {{"nombre": "string", "cantidad": "string", "unidad": "string"}}
  ],
  "pasos_preparacion": ["string", "string"],
  "tiempo_estimado": "string (ej: 30 minutos)",
  "nivel_dificultad": "Fácil | Intermedio | Difícil"
}}

Usa solo los ingredientes listados. No inventes ingredientes que no están en el inventario.
"""
    return prompt


def parsear_respuesta_llm(respuesta_raw: str) -> RecetaGenerada:
    """
    Parsea la respuesta del LLM extrayendo el JSON estructurado.
    Maneja casos donde el LLM agrega texto antes/después del JSON.

    Args:
        respuesta_raw: Respuesta textual cruda del LLM.

    Returns:
        Objeto RecetaGenerada validado por Pydantic.

    Raises:
        ValueError: Si no se puede extraer un JSON válido con el esquema esperado.
    """
    if not respuesta_raw or not respuesta_raw.strip():
        raise ValueError("La respuesta del LLM está vacía.")

    # Intentar extraer bloque JSON con regex (el LLM puede añadir markdown)
    json_match = re.search(r"\{[\s\S]*\}", respuesta_raw)
    if not json_match:
        raise ValueError(
            f"No se encontró un JSON válido en la respuesta del LLM. "
            f"Respuesta recibida: {respuesta_raw[:200]}..."
        )

    json_str = json_match.group(0)

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON malformado en respuesta del LLM: {e}") from e

    try:
        receta = RecetaGenerada(**data)
    except Exception as e:
        raise ValueError(f"El JSON del LLM no cumple el esquema esperado: {e}") from e

    return receta


async def generar_receta_desde_inventario(
    ingredientes: List[Dict[str, Any]]
) -> RecetaGenerada:
    """
    Orquesta el flujo completo:
    1. Construye el prompt a partir del inventario.
    2. Llama a la API de OpenRouter.
    3. Parsea y valida el JSON de respuesta.
    4. Retorna el objeto RecetaGenerada validado.

    Args:
        ingredientes: Lista de ingredientes del inventario del usuario.

    Returns:
        RecetaGenerada: Objeto con la receta estructurada lista para persistir.

    Raises:
        ValueError: Si el inventario está vacío o la respuesta es inválida.
        RuntimeError: Si la llamada a OpenRouter falla.
    """
    if not ingredientes:
        raise ValueError("El inventario está vacío. Añade ingredientes antes de generar una receta.")

    prompt = construir_prompt(ingredientes)
    logger.info(f"Generando receta para {len(ingredientes)} ingredientes.")

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Generador de Recetas con Inventario",
    }

    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "temperature": 0.7,
        "max_tokens": 1024,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as e:
        logger.error(f"Error HTTP de OpenRouter: {e.response.status_code} — {e.response.text}")
        raise RuntimeError(
            f"Error al contactar OpenRouter: HTTP {e.response.status_code}"
        ) from e
    except httpx.RequestError as e:
        logger.error(f"Error de red al contactar OpenRouter: {e}")
        raise RuntimeError("No se pudo establecer conexión con OpenRouter.") from e

    respuesta_data = response.json()
    try:
        contenido = respuesta_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Formato inesperado en respuesta de OpenRouter: {e}") from e

    logger.info("Respuesta recibida del LLM. Parseando JSON...")
    receta = parsear_respuesta_llm(contenido)
    logger.info(f"Receta generada exitosamente: '{receta.nombre_plato}'")
    return receta
