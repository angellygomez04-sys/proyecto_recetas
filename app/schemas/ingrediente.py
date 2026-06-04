"""
schemas/ingrediente.py — Schemas Pydantic para el inventario de ingredientes.
"""
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional


class IngredienteBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100, description="Nombre del ingrediente")
    cantidad: float = Field(..., gt=0, description="Cantidad (debe ser mayor a 0)")
    unidad: str = Field(..., min_length=1, max_length=50, description="Unidad de medida (kg, g, ml, etc.)")

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre del ingrediente no puede estar vacío o solo contener espacios.")
        return v.strip().lower()

    @field_validator("unidad")
    @classmethod
    def unidad_valida(cls, v: str) -> str:
        unidades_validas = {
            "kg", "g", "mg", "litros", "ml", "tazas", "cucharadas",
            "cucharaditas", "unidades", "piezas", "rebanadas", "dientes",
            "ramas", "hojas", "pizca", "al gusto"
        }
        if v.strip().lower() not in unidades_validas:
            raise ValueError(
                f"Unidad '{v}' no reconocida. Use: {', '.join(sorted(unidades_validas))}"
            )
        return v.strip().lower()


class IngredienteCreate(IngredienteBase):
    pass


class IngredienteUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    cantidad: Optional[float] = Field(None, gt=0)
    unidad: Optional[str] = Field(None, min_length=1, max_length=50)


class IngredienteResponse(IngredienteBase):
    id: int
    usuario_id: int
    created_at: datetime

    class Config:
        from_attributes = True
