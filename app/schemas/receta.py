"""
schemas/receta.py — Schemas Pydantic para recetas generadas por el LLM.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Any


class IngredienteReceta(BaseModel):
    """Sub-schema para un ingrediente dentro de la receta generada."""
    nombre: str
    cantidad: str      # Ej: "200g", "1 taza"
    unidad: str


class RecetaGenerada(BaseModel):
    """
    Schema que modela el JSON estructurado que devuelve el LLM.
    Este es el contrato que el LLM debe cumplir.
    """
    nombre_plato: str = Field(..., description="Nombre del plato a preparar")
    ingredientes: List[IngredienteReceta] = Field(..., description="Lista de ingredientes con cantidades")
    pasos_preparacion: List[str] = Field(..., description="Pasos de preparación ordenados")
    tiempo_estimado: str = Field(..., description="Tiempo total de preparación (ej. '30 minutos')")
    nivel_dificultad: str = Field(..., description="Fácil, Intermedio o Difícil")


class RecetaCreate(BaseModel):
    """Schema para solicitar la generación de una receta (no requiere body, usa inventario del usuario)."""
    pass


class RecetaResponse(BaseModel):
    id: int
    nombre_plato: str
    ingredientes_json: Any
    pasos_preparacion: Any
    tiempo_estimado: str
    nivel_dificultad: str
    inventario_usado: Optional[Any]
    usuario_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class RecetaResumen(BaseModel):
    """Vista resumida para el listado del historial."""
    id: int
    nombre_plato: str
    tiempo_estimado: str
    nivel_dificultad: str
    created_at: datetime
    promedio_calificacion: Optional[float] = None

    class Config:
        from_attributes = True
