"""
tests/conftest.py — Fixtures compartidos para toda la suite de pruebas.
Configura la base de datos SQLite en memoria para aislar los tests del PostgreSQL real.

Estrategia de parcheo:
  1. Sobreescribir DATABASE_URL ANTES de importar cualquier módulo de la app.
  2. Parchear app.database.engine y SessionLocal con el engine SQLite de tests.
  3. Sobrescribir la dependencia get_db de FastAPI con la sesión SQLite.
  4. El lifespan de main.py usa Base.metadata.create_all(bind=engine) —
     al parchear app.database.engine apuntará a SQLite.
"""
import os

# ─── PASO 1: Sobreescribir DATABASE_URL antes de cualquier importación ───────
os.environ["DATABASE_URL"] = "sqlite:///./test_parcial.db"
os.environ.setdefault("SECRET_KEY", "test_secret_key_para_pruebas_unitarias_32chars!")
os.environ.setdefault("OPENROUTER_API_KEY", "sk-test-fake-key-not-used-in-unit-tests")
os.environ.setdefault("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
os.environ.setdefault("APP_ENV", "testing")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ─── PASO 2: Crear engine SQLite para tests ───────────────────────────────────
SQLALCHEMY_DATABASE_URL_TEST = "sqlite:///./test_parcial.db"

engine_test = create_engine(
    SQLALCHEMY_DATABASE_URL_TEST,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)

# ─── PASO 3: Parchear app.database antes de importar main ────────────────────
import app.database as db_module
db_module.engine = engine_test
db_module.SessionLocal = TestingSessionLocal

# Ahora es seguro importar la app
from app.database import Base, get_db
from app.main import app


def override_get_db():
    """
    Sobreescribe la dependencia de DB para usar SQLite en tests.
    Garantiza que los tests no toquen PostgreSQL de desarrollo.
    """
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """
    Crea las tablas al inicio de la sesión de pruebas y las elimina al final.
    scope='session' → se ejecuta solo una vez por sesión completa de pytest.
    """
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)
    engine_test.dispose()  # Cerrar todas las conexiones activas
    try:
        if os.path.exists("./test_parcial.db"):
            os.remove("./test_parcial.db")
    except PermissionError:
        pass  # En Windows, el archivo puede estar bloqueado; no es crítico


@pytest.fixture()
def client(setup_test_db):
    """
    Cliente HTTP de prueba con la dependencia de DB sobrescrita.
    Desactiva el lifespan para evitar el create_all de main.py que
    intentaría conectar a PostgreSQL.
    """
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def usuario_registrado(client):
    """
    Crea un usuario de prueba y retorna sus credenciales.
    Si el usuario ya existe (de un test anterior), continúa sin error.
    """
    payload = {
        "nombre": "Usuario Test",
        "email": "test@parcial.com",
        "password": "password123",
    }
    client.post("/auth/register", json=payload)
    return payload


@pytest.fixture()
def auth_headers(client, usuario_registrado):
    """Retorna los headers con Bearer token para requests autenticadas."""
    login_res = client.post(
        "/auth/login",
        json={
            "email": usuario_registrado["email"],
            "password": usuario_registrado["password"],
        },
    )
    token = login_res.json().get("access_token", "")
    return {"Authorization": f"Bearer {token}"}
