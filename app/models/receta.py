"""
models/receta.py — Modelo ORM para la tabla 'recetas'.
Almacena las recetas generadas por el LLM, ya parseadas como JSON estructurado.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Receta(Base):
    __tablename__ = "recetas"

    id = Column(Integer, primary_key=True, index=True)
    nombre_plato = Column(String(255), nullable=False)
    ingredientes_json = Column(JSON, nullable=False)   # Lista de {nombre, cantidad, unidad}
    pasos_preparacion = Column(JSON, nullable=False)   # Lista de strings
    tiempo_estimado = Column(String(50), nullable=False)
    nivel_dificultad = Column(String(50), nullable=False)
    inventario_usado = Column(JSON, nullable=True)     # Snapshot del inventario que originó la receta
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relaciones
    usuario = relationship("Usuario", back_populates="recetas")
    calificaciones = relationship(
        "Calificacion", back_populates="receta", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Receta id={self.id} nombre={self.nombre_plato}>"
