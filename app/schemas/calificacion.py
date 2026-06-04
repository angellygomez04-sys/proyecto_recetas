"""
schemas/calificacion.py — Schemas Pydantic para calificaciones de recetas.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class CalificacionCreate(BaseModel):
    estrellas: int = Field(..., ge=1, le=5, description="Calificación del 1 al 5")
    comentario: Optional[str] = Field(None, max_length=500, description="Comentario opcional")


class CalificacionResponse(BaseModel):
    id: int
    estrellas: int
    comentario: Optional[str]
    receta_id: int
    usuario_id: int
    created_at: datetime

    class Config:
        from_attributes = True
