"""
services/auth_service.py — Lógica de autenticación JWT.
Maneja hashing de contraseñas, creación de tokens y verificación.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.usuario import Usuario

settings = get_settings()

# Contexto de hashing bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Genera el hash bcrypt de una contraseña en texto plano."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compara contraseña en texto plano con su hash almacenado."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Genera un JWT firmado con los datos del payload.
    Incluye la fecha de expiración (exp) como claim estándar.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Optional[str]:
    """
    Decodifica el JWT y retorna el email del usuario.
    Retorna None si el token es inválido o ha expirado.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: Optional[str] = payload.get("sub")
        return email
    except JWTError:
        return None


def get_usuario_by_email(db: Session, email: str) -> Optional[Usuario]:
    """Busca un usuario en la base de datos por su email."""
    return db.query(Usuario).filter(Usuario.email == email).first()


def authenticate_usuario(db: Session, email: str, password: str) -> Optional[Usuario]:
    """
    Autentica un usuario verificando email y contraseña.
    Retorna el usuario si las credenciales son válidas, None en caso contrario.
    """
    usuario = get_usuario_by_email(db, email)
    if not usuario:
        return None
    if not verify_password(password, usuario.hashed_password):
        return None
    return usuario
