"""
models/calificacion.py — Modelo ORM para la tabla 'calificaciones'.
Permite calificar recetas del 1 al 5.
"""
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Calificacion(Base):
    __tablename__ = "calificaciones"
    __table_args__ = (
        CheckConstraint("estrellas >= 1 AND estrellas <= 5", name="check_estrellas_rango"),
    )

    id = Column(Integer, primary_key=True, index=True)
    estrellas = Column(Integer, nullable=False)         # 1–5
    comentario = Column(String(500), nullable=True)
    receta_id = Column(Integer, ForeignKey("recetas.id", ondelete="CASCADE"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relaciones
    receta = relationship("Receta", back_populates="calificaciones")
    usuario = relationship("Usuario")

    def __repr__(self) -> str:
        return f"<Calificacion id={self.id} receta_id={self.receta_id} estrellas={self.estrellas}>"
