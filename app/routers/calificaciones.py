"""
routers/calificaciones.py — Endpoints para calificar y consultar calificaciones de recetas.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.calificacion import Calificacion
from app.models.receta import Receta
from app.models.usuario import Usuario
from app.schemas.calificacion import CalificacionCreate, CalificacionResponse

router = APIRouter(prefix="/calificaciones", tags=["Calificaciones"])


@router.post(
    "/receta/{receta_id}",
    response_model=CalificacionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Calificar una receta (1 a 5 estrellas)",
)
def calificar_receta(
    receta_id: int,
    payload: CalificacionCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    # Verificar que la receta existe y pertenece al usuario
    receta = (
        db.query(Receta)
        .filter(Receta.id == receta_id, Receta.usuario_id == current_user.id)
        .first()
    )
    if not receta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Receta con id={receta_id} no encontrada.",
        )

    # Verificar que el usuario no haya calificado ya esta receta
    existente = (
        db.query(Calificacion)
        .filter(
            Calificacion.receta_id == receta_id,
            Calificacion.usuario_id == current_user.id,
        )
        .first()
    )
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya calificaste esta receta. Solo se permite una calificación por receta.",
        )

    nueva_calificacion = Calificacion(
        estrellas=payload.estrellas,
        comentario=payload.comentario,
        receta_id=receta_id,
        usuario_id=current_user.id,
    )
    db.add(nueva_calificacion)
    db.commit()
    db.refresh(nueva_calificacion)
    return nueva_calificacion


@router.get(
    "/receta/{receta_id}",
    response_model=List[CalificacionResponse],
    summary="Listar calificaciones de una receta",
)
def listar_calificaciones(
    receta_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    # Verificar que la receta pertenece al usuario
    receta = (
        db.query(Receta)
        .filter(Receta.id == receta_id, Receta.usuario_id == current_user.id)
        .first()
    )
    if not receta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Receta con id={receta_id} no encontrada.",
        )

    return (
        db.query(Calificacion)
        .filter(Calificacion.receta_id == receta_id)
        .order_by(Calificacion.created_at.desc())
        .all()
    )
