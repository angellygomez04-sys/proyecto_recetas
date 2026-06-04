"""
main.py — Punto de entrada principal de la aplicación FastAPI.
Configura la app, monta los routers, las rutas del frontend y
crea las tablas de la base de datos al iniciar.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine, get_db, Base
from app.models import Usuario, Ingrediente, Receta, Calificacion  # noqa: F401 — necesario para crear tablas
from app.routers.auth import router as auth_router
from app.routers.ingredientes import router as ingredientes_router
from app.routers.recetas import router as recetas_router
from app.routers.calificaciones import router as calificaciones_router
from app.dependencies import get_current_user

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()

# Rutas base
BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ciclo de vida de la aplicación: crea tablas al iniciar."""
    logger.info("🚀 Iniciando aplicación — creando tablas en la base de datos...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Tablas creadas exitosamente.")
    yield
    logger.info("🛑 Aplicación detenida.")


# ─── Instancia de la aplicación ─────────────────────────────────────────────
app = FastAPI(
    title="Generador de Recetas con Inventario",
    description=(
        "API REST para gestionar un inventario personal de ingredientes y "
        "generar recetas automáticamente usando un LLM (OpenRouter). "
        "Incluye autenticación JWT, historial de recetas y calificaciones."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── Archivos estáticos ──────────────────────────────────────────────────────
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# ─── Templates Jinja2 ────────────────────────────────────────────────────────
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# ─── Routers API ─────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(ingredientes_router)
app.include_router(recetas_router)
app.include_router(calificaciones_router)


# ─── Rutas Frontend (Jinja2) ─────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home(request: Request):
    """Página de inicio — redirige al login si no hay sesión."""
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
async def dashboard(request: Request):
    """
    Dashboard principal del usuario.
    La autenticación real se maneja en el frontend con el JWT almacenado en localStorage.
    """
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/receta/{receta_id}", response_class=HTMLResponse, include_in_schema=False)
async def receta_detalle_page(request: Request, receta_id: int):
    return templates.TemplateResponse(
        "receta_detalle.html", {"request": request, "receta_id": receta_id}
    )


# ─── Health check ────────────────────────────────────────────────────────────
@app.get("/health", tags=["Sistema"], summary="Verificar estado del servicio")
def health_check(db: Session = Depends(get_db)):
    """Endpoint de salud para monitoreo y Docker healthcheck."""
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return {
        "status": "ok",
        "database": db_status,
        "version": "1.0.0",
        "environment": settings.APP_ENV,
    }
