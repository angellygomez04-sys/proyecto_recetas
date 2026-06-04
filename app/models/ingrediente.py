"""
models/ingrediente.py — Modelo ORM para la tabla 'ingredientes'.
Representa el inventario personal de cada usuario.
"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Ingrediente(Base):
    __tablename__ = "ingredientes"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False, index=True)
    cantidad = Column(Float, nullable=False)
    unidad = Column(String(50), nullable=False)  # kg, g, litros, unidades, etc.
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relaciones
    usuario = relationship("Usuario", back_populates="ingredientes")

    def __repr__(self) -> str:
        return f"<Ingrediente id={self.id} nombre={self.nombre} cantidad={self.cantidad}{self.unidad}>"
