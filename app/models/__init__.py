"""models/__init__.py — Exporta todos los modelos para facilitar importaciones."""
from app.models.usuario import Usuario
from app.models.ingrediente import Ingrediente
from app.models.receta import Receta
from app.models.calificacion import Calificacion

__all__ = ["Usuario", "Ingrediente", "Receta", "Calificacion"]
