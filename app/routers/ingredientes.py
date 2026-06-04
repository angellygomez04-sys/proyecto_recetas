"""
routers/ingredientes.py — CRUD completo del inventario personal de ingredientes.
Todos los endpoints requieren autenticación JWT.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.ingrediente import Ingrediente
from app.models.usuario import Usuario
from app.schemas.ingrediente import IngredienteCreate, IngredienteUpdate, IngredienteResponse

router = APIRouter(prefix="/ingredientes", tags=["Inventario de Ingredientes"])


@router.get(
    "/",
    response_model=List[IngredienteResponse],
    summary="Listar ingredientes del inventario",
)
def listar_ingredientes(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Devuelve todos los ingredientes del inventario del usuario autenticado."""
    return (
        db.query(Ingrediente)
        .filter(Ingrediente.usuario_id == current_user.id)
        .order_by(Ingrediente.nombre)
        .all()
    )


@router.post(
    "/",
    response_model=IngredienteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Añadir ingrediente al inventario",
)
def crear_ingrediente(
    payload: IngredienteCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Añade un nuevo ingrediente al inventario del usuario autenticado."""
    # Verificar que no exista un ingrediente con el mismo nombre para este usuario
    existente = (
        db.query(Ingrediente)
        .filter(
            Ingrediente.usuario_id == current_user.id,
            Ingrediente.nombre == payload.nombre,
        )
        .first()
    )
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya tienes '{payload.nombre}' en tu inventario. Actualiza su cantidad.",
        )

    nuevo = Ingrediente(
        nombre=payload.nombre,
        cantidad=payload.cantidad,
        unidad=payload.unidad,
        usuario_id=current_user.id,
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.get(
    "/{ingrediente_id}",
    response_model=IngredienteResponse,
    summary="Obtener un ingrediente por ID",
)
def obtener_ingrediente(
    ingrediente_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    ingrediente = (
        db.query(Ingrediente)
        .filter(
            Ingrediente.id == ingrediente_id,
            Ingrediente.usuario_id == current_user.id,
        )
        .first()
    )
    if not ingrediente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingrediente con id={ingrediente_id} no encontrado.",
        )
    return ingrediente


@router.put(
    "/{ingrediente_id}",
    response_model=IngredienteResponse,
    summary="Actualizar un ingrediente",
)
def actualizar_ingrediente(
    ingrediente_id: int,
    payload: IngredienteUpdate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    ingrediente = (
        db.query(Ingrediente)
        .filter(
            Ingrediente.id == ingrediente_id,
            Ingrediente.usuario_id == current_user.id,
        )
        .first()
    )
    if not ingrediente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingrediente con id={ingrediente_id} no encontrado.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for campo, valor in update_data.items():
        setattr(ingrediente, campo, valor)

    db.commit()
    db.refresh(ingrediente)
    return ingrediente


@router.delete(
    "/{ingrediente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un ingrediente del inventario",
)
def eliminar_ingrediente(
    ingrediente_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    ingrediente = (
        db.query(Ingrediente)
        .filter(
            Ingrediente.id == ingrediente_id,
            Ingrediente.usuario_id == current_user.id,
        )
        .first()
    )
    if not ingrediente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingrediente con id={ingrediente_id} no encontrado.",
        )

    db.delete(ingrediente)
    db.commit()
