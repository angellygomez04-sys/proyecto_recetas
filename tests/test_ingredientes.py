"""
tests/test_ingredientes.py — Pruebas unitarias para validación del schema de ingredientes.

Cubre:
  - Prueba 1: Nombre vacío o solo espacios debe fallar la validación.
  - Prueba 2: Cantidad negativa o cero debe fallar la validación.
  - Prueba 3: Unidad no reconocida debe fallar la validación.
  - Prueba 4: Ingrediente válido debe pasar la validación correctamente.
"""
import pytest
from pydantic import ValidationError

from app.schemas.ingrediente import IngredienteCreate


class TestValidacionIngredienteSchema:
    """Suite de pruebas para validaciones del schema IngredienteCreate."""

    # ─── Prueba 1: Nombre vacío ──────────────────────────────────
    def test_nombre_vacio_falla_validacion(self):
        """
        Un ingrediente con nombre vacío debe lanzar ValidationError.
        El validador 'nombre_no_vacio' impide strings vacíos o solo espacios.
        """
        with pytest.raises(ValidationError) as exc_info:
            IngredienteCreate(nombre="", cantidad=2.0, unidad="kg")

        errores = exc_info.value.errors()
        campos = [e["loc"][0] for e in errores]
        assert "nombre" in campos, "Se esperaba un error en el campo 'nombre'"

    # ─── Prueba extra: Nombre solo espacios ─────────────────────
    def test_nombre_solo_espacios_falla_validacion(self):
        """Nombre con solo espacios en blanco también debe fallar."""
        with pytest.raises(ValidationError):
            IngredienteCreate(nombre="   ", cantidad=1.0, unidad="g")

    # ─── Prueba 2: Cantidad negativa ─────────────────────────────
    def test_cantidad_negativa_falla_validacion(self):
        """
        Una cantidad negativa o cero debe lanzar ValidationError.
        El campo `cantidad` tiene la restricción `gt=0`.
        """
        with pytest.raises(ValidationError) as exc_info:
            IngredienteCreate(nombre="arroz", cantidad=-5.0, unidad="kg")

        errores = exc_info.value.errors()
        campos = [e["loc"][0] for e in errores]
        assert "cantidad" in campos, "Se esperaba un error en el campo 'cantidad'"

    def test_cantidad_cero_falla_validacion(self):
        """Cantidad igual a 0 también debe fallar (gt=0 no incluye cero)."""
        with pytest.raises(ValidationError):
            IngredienteCreate(nombre="leche", cantidad=0, unidad="litros")

    # ─── Prueba 3: Unidad inválida ────────────────────────────────
    def test_unidad_invalida_falla_validacion(self):
        """Una unidad no reconocida en el set de unidades válidas debe fallar."""
        with pytest.raises(ValidationError) as exc_info:
            IngredienteCreate(nombre="tomate", cantidad=3.0, unidad="barriles")

        errores = exc_info.value.errors()
        campos = [e["loc"][0] for e in errores]
        assert "unidad" in campos, "Se esperaba un error en el campo 'unidad'"

    # ─── Prueba 4: Ingrediente completamente válido ───────────────
    def test_ingrediente_valido_pasa_validacion(self):
        """Un ingrediente con todos los campos correctos debe crearse sin errores."""
        ingrediente = IngredienteCreate(
            nombre="Harina de trigo",
            cantidad=500.0,
            unidad="g",
        )
        # El validador normaliza el nombre a minúsculas y la unidad también
        assert ingrediente.nombre == "harina de trigo"
        assert ingrediente.cantidad == 500.0
        assert ingrediente.unidad == "g"
