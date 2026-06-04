# 🍳 Generador de Recetas con Inventario

> API REST con Python/FastAPI que genera recetas personalizadas usando IA (LLM) a partir del inventario de ingredientes del usuario.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python)](https://python.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?style=flat&logo=postgresql)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat&logo=docker)](https://docker.com)

---

## ✨ Características

- 🔐 **Autenticación JWT** — Registro y login seguros con bcrypt + HS256
- 🥕 **Gestión de Inventario** — CRUD completo de ingredientes personales
- 🤖 **Generación de Recetas con IA** — OpenRouter LLM → JSON estructurado
- 📖 **Historial de Recetas** — Visualiza y elimina recetas generadas
- ⭐ **Sistema de Calificaciones** — Califica recetas del 1 al 5
- 📋 **Swagger Automático** — Documentación interactiva en `/docs`
- 🐳 **Docker Compose** — App + PostgreSQL en contenedores separados

---

## 🏗️ Arquitectura

```
Browser/Frontend (HTML + Jinja2)
          ↓ HTTPS
       Nginx (Reverse Proxy)
          ↓
    FastAPI App (:8000)
     ├── /auth     → JWT auth
     ├── /ingredientes → Inventario CRUD
     ├── /recetas  → Generación LLM + historial
     └── /calificaciones → Ratings
          ↓                    ↓
    PostgreSQL DB        OpenRouter API
    (SQLAlchemy ORM)     (LLM: Gemma-4-31B)
```

### Tablas de la Base de Datos

| Tabla | Descripción |
|-------|-------------|
| `usuarios` | Cuentas de usuario con contraseñas hasheadas |
| `ingredientes` | Inventario personal por usuario |
| `recetas` | Recetas generadas con JSON del LLM |
| `calificaciones` | Ratings 1–5 por receta y usuario |

---

## 🚀 Inicio Rápido

### Con Docker Compose (Recomendado)

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd Parcial

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con tu API key de OpenRouter y una SECRET_KEY segura

# 3. Levantar los servicios
docker compose up -d --build

# 4. Verificar que todo funciona
curl http://localhost:8000/health
```

Visita `http://localhost:8000` para la interfaz web.
Visita `http://localhost:8000/docs` para Swagger.

### Desarrollo Local (sin Docker)

```bash
# Crear entorno virtual
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Configurar .env (apuntar DATABASE_URL a PostgreSQL local)
cp .env.example .env

# Ejecutar la app
uvicorn app.main:app --reload
```

---

## 🧪 Pruebas

```bash
# Ejecutar suite completa con cobertura
pytest

# Solo las pruebas de una clase
pytest tests/test_llm_service.py -v

# Ver reporte de cobertura HTML
pytest --cov-report=html
open htmlcov/index.html
```

**Pruebas incluidas (≥6):**

| Archivo | Prueba | Descripción |
|---------|--------|-------------|
| `test_ingredientes.py` | `test_nombre_vacio_falla_validacion` | Nombre vacío → ValidationError |
| `test_ingredientes.py` | `test_cantidad_negativa_falla_validacion` | Cantidad < 0 → ValidationError |
| `test_ingredientes.py` | `test_unidad_invalida_falla_validacion` | Unidad no reconocida → ValidationError |
| `test_ingredientes.py` | `test_ingrediente_valido_pasa_validacion` | Schema válido → objeto correcto |
| `test_llm_service.py` | `test_prompt_contiene_ingredientes` | Prompt incluye todos los ingredientes |
| `test_llm_service.py` | `test_parseo_json_valido` | JSON bien formado → RecetaGenerada |
| `test_llm_service.py` | `test_parseo_json_malformado_lanza_valueerror` | JSON roto → ValueError |
| `test_llm_service.py` | `test_parseo_sin_json_lanza_valueerror` | Texto puro → ValueError |
| `test_api.py` | `test_registro_exitoso` | POST /auth/register → 201 |
| `test_api.py` | `test_listar_ingredientes_sin_token_retorna_401` | Sin JWT → 401 |

---

## 📁 Estructura del Proyecto

```
Parcial/
├── app/
│   ├── main.py              ← FastAPI app, lifespan, rutas frontend
│   ├── config.py            ← Settings (pydantic-settings + .env)
│   ├── database.py          ← SQLAlchemy engine + SessionLocal
│   ├── dependencies.py      ← get_current_user (JWT → Usuario)
│   ├── models/              ← ORM: Usuario, Ingrediente, Receta, Calificacion
│   ├── routers/             ← Endpoints: auth, ingredientes, recetas, calificaciones
│   ├── schemas/             ← Pydantic: validación request/response
│   └── services/
│       ├── auth_service.py  ← bcrypt + JWT
│       └── llm_service.py   ← OpenRouter → JSON estructurado
├── tests/
│   ├── conftest.py          ← SQLite en memoria, fixtures
│   ├── test_ingredientes.py ← Validación de schema
│   ├── test_llm_service.py  ← Prompt + parseo JSON
│   └── test_api.py          ← Endpoints de integración
├── templates/               ← HTML + Jinja2
├── static/                  ← favicon.ico
├── .env.example             ← Plantilla de secretos
├── .gitignore               ← Incluye .env
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── pytest.ini
```

---

## 🔑 Variables de Entorno

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `DATABASE_URL` | Conexión a PostgreSQL | `postgresql://user:pass@db:5432/db` |
| `SECRET_KEY` | Clave para firmar JWT | `openssl rand -hex 32` |
| `ALGORITHM` | Algoritmo JWT | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Expiración del token | `60` |
| `OPENROUTER_API_KEY` | API key de OpenRouter | `sk-or-v1-...` |
| `OPENROUTER_MODEL` | Modelo LLM a usar | `google/gemma-4-31b-it:free` |

> ⚠️ **Nunca subas el `.env` al repositorio. Está en `.gitignore`.**

---

## 📚 Documentación del Equipo

- [/docs](http://localhost:8000/docs) — Swagger UI (en ejecución)

---

## 👥 Equipo

| Rol | Responsabilidad |
|-----|-----------------|
| Estudiante 1 | Backend y Autenticación JWT |
| Estudiante 2 | Base de Datos e Infraestructura Docker |
| Estudiante 3 | Integración LLM (OpenRouter) |
| Estudiante 4 | Pruebas pytest y Frontend |
