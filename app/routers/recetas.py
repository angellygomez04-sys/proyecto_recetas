"""
routers/recetas.py — Endpoints para generar, listar y eliminar recetas.
La generación invoca el LLM service y persiste el resultado.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.ingrediente import Ingrediente
from app.models.receta import Receta
from app.models.calificacion import Calificacion
from app.models.usuario import Usuario
from app.schemas.receta import RecetaResponse, RecetaResumen
from app.services import llm_service

router = APIRouter(prefix="/recetas", tags=["Recetas"])


@router.post(
    "/generar",
    response_model=RecetaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generar receta desde inventario",
    description=(
        "Toma el inventario actual del usuario, llama al LLM (OpenRouter) "
        "y guarda la receta estructurada en la base de datos."
    ),
)
async def generar_receta(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    # 1. Obtener el inventario actual del usuario
    ingredientes_db = (
        db.query(Ingrediente)
        .filter(Ingrediente.usuario_id == current_user.id)
        .all()
    )

    if not ingredientes_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tu inventario está vacío. Añade ingredientes antes de generar una receta.",
        )

    # 2. Preparar payload para el LLM
    inventario_payload = [
        {"nombre": ing.nombre, "cantidad": ing.cantidad, "unidad": ing.unidad}
        for ing in ingredientes_db
    ]

    # 3. Llamar al LLM service
    try:
        receta_generada = await llm_service.generar_receta_desde_inventario(inventario_payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al procesar la respuesta del LLM: {str(e)}",
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Servicio LLM no disponible: {str(e)}",
        )

    # 4. Persistir la receta en la base de datos
    nueva_receta = Receta(
        nombre_plato=receta_generada.nombre_plato,
        ingredientes_json=[ing.model_dump() for ing in receta_generada.ingredientes],
        pasos_preparacion=receta_generada.pasos_preparacion,
        tiempo_estimado=receta_generada.tiempo_estimado,
        nivel_dificultad=receta_generada.nivel_dificultad,
        inventario_usado=inventario_payload,
        usuario_id=current_user.id,
    )
    db.add(nueva_receta)
    db.commit()
    db.refresh(nueva_receta)
    return nueva_receta


@router.get(
    "/",
    response_model=List[RecetaResumen],
    summary="Historial de recetas generadas",
)
def listar_recetas(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Devuelve el historial de recetas del usuario con promedio de calificaciones."""
    recetas = (
        db.query(
            Receta,
            func.avg(Calificacion.estrellas).label("promedio_calificacion"),
        )
        .outerjoin(Calificacion, Calificacion.receta_id == Receta.id)
        .filter(Receta.usuario_id == current_user.id)
        .group_by(Receta.id)
        .order_by(Receta.created_at.desc())
        .all()
    )

    resultado = []
    for receta, promedio in recetas:
        resultado.append(
            RecetaResumen(
                id=receta.id,
                nombre_plato=receta.nombre_plato,
                tiempo_estimado=receta.tiempo_estimado,
                nivel_dificultad=receta.nivel_dificultad,
                created_at=receta.created_at,
                promedio_calificacion=round(promedio, 1) if promedio else None,
            )
        )
    return resultado


@router.get(
    "/{receta_id}",
    response_model=RecetaResponse,
    summary="Obtener detalle de una receta",
)
def obtener_receta(
    receta_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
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
    return receta


@router.delete(
    "/{receta_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una receta del historial",
)
def eliminar_receta(
    receta_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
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
    db.delete(receta)
    db.commit()
