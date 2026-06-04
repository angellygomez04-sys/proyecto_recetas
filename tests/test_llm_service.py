"""
tests/test_llm_service.py — Pruebas unitarias para el servicio LLM.

Cubre:
  - Prueba 5: Generación correcta del prompt desde lista de ingredientes.
  - Prueba 6: Parseo exitoso de un JSON bien formado del LLM.
  - Prueba 7: Parseo de JSON malformado lanza ValueError controlado.
  - Prueba 8: Inventario vacío en construir_prompt lanza ValueError.
  - Prueba 9: Respuesta LLM sin JSON lanza ValueError.
  - Prueba 10: JSON con esquema incorrecto (sin campo requerido) lanza ValueError.
"""
import pytest

from app.services.llm_service import construir_prompt, parsear_respuesta_llm


class TestConstruirPrompt:
    """Pruebas para la función construir_prompt."""

    INGREDIENTES_EJEMPLO = [
        {"nombre": "tomate", "cantidad": 3, "unidad": "unidades"},
        {"nombre": "cebolla", "cantidad": 1, "unidad": "unidades"},
        {"nombre": "aceite de oliva", "cantidad": 2, "unidad": "cucharadas"},
    ]

    # ─── Prueba 5: Generación del prompt ──────────────────────────
    def test_prompt_contiene_ingredientes(self):
        """
        El prompt generado debe incluir cada ingrediente del inventario.
        Garantiza que el LLM recibe la información correcta para generar la receta.
        """
        prompt = construir_prompt(self.INGREDIENTES_EJEMPLO)

        assert "tomate" in prompt, "El prompt debe contener 'tomate'"
        assert "cebolla" in prompt, "El prompt debe contener 'cebolla'"
        assert "aceite de oliva" in prompt, "El prompt debe contener 'aceite de oliva'"

    def test_prompt_indica_formato_json(self):
        """El prompt debe especificar que la respuesta debe ser JSON."""
        prompt = construir_prompt(self.INGREDIENTES_EJEMPLO)
        assert "JSON" in prompt, "El prompt debe mencionar el formato JSON"
        assert "nombre_plato" in prompt, "El prompt debe incluir el campo 'nombre_plato'"
        assert "pasos_preparacion" in prompt, "El prompt debe incluir 'pasos_preparacion'"

    def test_prompt_inventario_vacio_lanza_error(self):
        """
        Un inventario vacío no puede generar un prompt válido.
        El servicio debe rechazarlo antes de llamar al LLM.
        """
        with pytest.raises(ValueError, match="no puede estar vacía"):
            construir_prompt([])


class TestParsearRespuestaLLM:
    """Pruebas para la función parsear_respuesta_llm."""

    JSON_VALIDO = """{
        "nombre_plato": "Ensalada de Tomate con Cebolla",
        "ingredientes": [
            {"nombre": "tomate", "cantidad": "3", "unidad": "unidades"},
            {"nombre": "cebolla", "cantidad": "1", "unidad": "unidades"}
        ],
        "pasos_preparacion": [
            "Lavar y cortar los tomates en rodajas.",
            "Picar la cebolla finamente.",
            "Mezclar con aceite de oliva y servir."
        ],
        "tiempo_estimado": "10 minutos",
        "nivel_dificultad": "Fácil"
    }"""

    # ─── Prueba 6: Parseo correcto del JSON ──────────────────────
    def test_parseo_json_valido(self):
        """
        Un JSON bien formado y con el esquema correcto debe retornar
        un objeto RecetaGenerada con todos los campos correctos.
        """
        receta = parsear_respuesta_llm(self.JSON_VALIDO)

        assert receta.nombre_plato == "Ensalada de Tomate con Cebolla"
        assert len(receta.ingredientes) == 2
        assert len(receta.pasos_preparacion) == 3
        assert receta.tiempo_estimado == "10 minutos"
        assert receta.nivel_dificultad == "Fácil"

    def test_parseo_json_con_texto_extra(self):
        """
        El LLM a veces agrega texto antes/después del JSON.
        El parseo debe extraer el JSON correctamente usando regex.
        """
        respuesta_con_texto = (
            "Aquí tienes la receta que pediste:\n"
            + self.JSON_VALIDO
            + "\n¡Buen provecho!"
        )
        receta = parsear_respuesta_llm(respuesta_con_texto)
        assert receta.nombre_plato == "Ensalada de Tomate con Cebolla"

    # ─── Prueba 7: JSON malformado ────────────────────────────────
    def test_parseo_json_malformado_lanza_valueerror(self):
        """
        Una respuesta con JSON roto (syntax error) debe lanzar ValueError.
        Garantiza que el sistema no persiste datos corruptos.
        """
        respuesta_rota = '{"nombre_plato": "Sopa", "ingredientes": [ESTO ES INVÁLIDO}'

        with pytest.raises(ValueError, match="JSON malformado"):
            parsear_respuesta_llm(respuesta_rota)

    # ─── Prueba 8: Respuesta sin JSON ────────────────────────────
    def test_parseo_sin_json_lanza_valueerror(self):
        """Una respuesta de texto puro sin ningún JSON debe lanzar ValueError."""
        respuesta_texto_puro = "Lo siento, no puedo generar esa receta porque..."

        with pytest.raises(ValueError, match="No se encontró un JSON válido"):
            parsear_respuesta_llm(respuesta_texto_puro)

    # ─── Prueba extra: Respuesta vacía ───────────────────────────
    def test_parseo_respuesta_vacia_lanza_valueerror(self):
        """Una respuesta completamente vacía del LLM debe lanzar ValueError."""
        with pytest.raises(ValueError, match="vacía"):
            parsear_respuesta_llm("")

    # ─── Prueba extra: JSON sin campo requerido ──────────────────
    def test_parseo_json_sin_campo_requerido_lanza_valueerror(self):
        """JSON válido pero sin el campo 'nivel_dificultad' debe fallar la validación Pydantic."""
        json_incompleto = """{
            "nombre_plato": "Sopa",
            "ingredientes": [],
            "pasos_preparacion": ["Hervir agua"],
            "tiempo_estimado": "5 minutos"
        }"""
        with pytest.raises(ValueError, match="esquema esperado"):
            parsear_respuesta_llm(json_incompleto)


class TestGenerarReceta:
    """Pruebas para la función asíncrona generar_receta_desde_inventario."""

    @pytest.mark.asyncio
    async def test_generar_receta_desde_inventario_exitoso(self):
        """Debe retornar un objeto RecetaGenerada si OpenRouter responde exitosamente."""
        from unittest.mock import AsyncMock, MagicMock, patch
        from app.services.llm_service import generar_receta_desde_inventario

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": """{
                            "nombre_plato": "Ensalada de Tomate",
                            "ingredientes": [{"nombre": "tomate", "cantidad": "3", "unidad": "unidades"}],
                            "pasos_preparacion": ["Cortar y servir"],
                            "tiempo_estimado": "5 minutos",
                            "nivel_dificultad": "Fácil"
                        }"""
                    }
                }
            ]
        }

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            ingredientes = [{"nombre": "tomate", "cantidad": 3, "unidad": "unidades"}]
            receta = await generar_receta_desde_inventario(ingredientes)

            assert receta.nombre_plato == "Ensalada de Tomate"
            assert len(receta.ingredientes) == 1
            assert receta.pasos_preparacion == ["Cortar y servir"]
            assert receta.tiempo_estimado == "5 minutos"
            assert receta.nivel_dificultad == "Fácil"
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_generar_receta_desde_inventario_error_http_lanza_runtimeerror(self):
        """Debe lanzar un RuntimeError si OpenRouter devuelve un error HTTP (ej: 404)."""
        from unittest.mock import AsyncMock, MagicMock, patch
        import httpx
        from app.services.llm_service import generar_receta_desde_inventario

        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Model not found"
        # raise_for_status raises HTTPStatusError
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            message="Not Found",
            request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"),
            response=mock_response
        )

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            ingredientes = [{"nombre": "tomate", "cantidad": 3, "unidad": "unidades"}]

            with pytest.raises(RuntimeError, match="Error al contactar OpenRouter: HTTP 404"):
                await generar_receta_desde_inventario(ingredientes)

    @pytest.mark.asyncio
    async def test_generar_receta_desde_inventario_vacio_lanza_valueerror(self):
        """Debe lanzar un ValueError si la lista de ingredientes está vacía."""
        from app.services.llm_service import generar_receta_desde_inventario
        with pytest.raises(ValueError, match="El inventario está vacío"):
            await generar_receta_desde_inventario([])

    @pytest.mark.asyncio
    async def test_generar_receta_desde_inventario_error_red_lanza_runtimeerror(self):
        """Debe lanzar un RuntimeError si hay una falla de red (httpx.RequestError)."""
        from unittest.mock import AsyncMock, patch
        import httpx
        from app.services.llm_service import generar_receta_desde_inventario

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.RequestError("Connection failed")
            ingredientes = [{"nombre": "tomate", "cantidad": 3, "unidad": "unidades"}]

            with pytest.raises(RuntimeError, match="No se pudo establecer conexión con OpenRouter"):
                await generar_receta_desde_inventario(ingredientes)

    @pytest.mark.asyncio
    async def test_generar_receta_desde_inventario_respuesta_inesperada_lanza_runtimeerror(self):
        """Debe lanzar un RuntimeError si la respuesta tiene una estructura de diccionario inesperada."""
        from unittest.mock import AsyncMock, MagicMock, patch
        from app.services.llm_service import generar_receta_desde_inventario

        mock_response = MagicMock()
        mock_response.status_code = 200
        # choices vacía para provocar IndexError
        mock_response.json.return_value = {"choices": []}

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            ingredientes = [{"nombre": "tomate", "cantidad": 3, "unidad": "unidades"}]

            with pytest.raises(RuntimeError, match="Formato inesperado en respuesta de OpenRouter"):
                await generar_receta_desde_inventario(ingredientes)

