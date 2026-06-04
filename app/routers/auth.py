"""
routers/auth.py — Endpoints de autenticación: registro, login y perfil propio.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioResponse, TokenResponse, LoginRequest
from app.services.auth_service import (
    hash_password,
    authenticate_usuario,
    create_access_token,
    get_usuario_by_email,
)

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post(
    "/register",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
    description="Crea una cuenta de usuario nueva. El email debe ser único en el sistema.",
)
def registrar_usuario(payload: UsuarioCreate, db: Session = Depends(get_db)):
    """
    Registra un nuevo usuario en el sistema.
    - Verifica que el email no esté duplicado (HTTP 409 si ya existe).
    - Almacena la contraseña como hash bcrypt (nunca en texto plano).
    """
    existente = get_usuario_by_email(db, email=payload.email)
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El email '{payload.email}' ya está registrado en el sistema.",
        )

    nuevo_usuario = Usuario(
        nombre=payload.nombre,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description=(
        "Autentica al usuario con email y contraseña. "
        "Retorna un JWT Bearer token que debe enviarse en el header "
        "`Authorization: Bearer <token>` para acceder a rutas protegidas."
    ),
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """
    Flujo de autenticación:
    1. Busca el usuario por email en la DB.
    2. Compara la contraseña con el hash bcrypt almacenado.
    3. Si es válida, genera y retorna un JWT firmado con HS256.
    """
    usuario = authenticate_usuario(db, email=payload.email, password=payload.password)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo electrónico o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(data={"sub": usuario.email})
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UsuarioResponse,
    summary="Obtener perfil del usuario autenticado",
    description="Retorna los datos del usuario que corresponde al JWT enviado.",
)
def mi_perfil(current_user: Usuario = Depends(get_current_user)):
    """
    Endpoint de introspección del token.
    Útil para que el frontend muestre el nombre del usuario autenticado.
    """
    return current_user
