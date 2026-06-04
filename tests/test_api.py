"""
tests/test_api.py — Pruebas de integración para los endpoints de la API REST.

Cubre:
  - Registro de usuario nuevo.
  - Login con credenciales correctas.
  - Acceso protegido sin token (401).
  - CRUD de ingredientes (creación y listado).
  - Generación de receta con inventario vacío (400).
"""
import pytest


class TestAuthEndpoints:
    """Pruebas para los endpoints de autenticación."""

    def test_registro_exitoso(self, client):
        """
        POST /auth/register con datos válidos debe retornar 201
        y el objeto del usuario creado.
        """
        payload = {
            "nombre": "Chef Test",
            "email": "chef_test_api@test.com",
            "password": "segura1234",
        }
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 201
        data = res.json()
        assert data["email"] == payload["email"]
        assert data["nombre"] == payload["nombre"]
        assert "hashed_password" not in data  # No debe exponer el hash

    def test_registro_email_duplicado_retorna_409(self, client):
        """Intentar registrar el mismo email dos veces debe retornar 409 Conflict."""
        payload = {
            "nombre": "Duplicado",
            "email": "duplicado@test.com",
            "password": "password99",
        }
        client.post("/auth/register", json=payload)
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 409

    def test_login_credenciales_correctas_retorna_token(self, client):
        """
        POST /auth/login con credenciales válidas debe retornar
        un access_token JWT de tipo 'bearer'.
        """
        # Primero registrar
        client.post("/auth/register", json={
            "nombre": "Login Test",
            "email": "login_test@test.com",
            "password": "password123",
        })
        # Luego hacer login
        res = client.post("/auth/login", json={
            "email": "login_test@test.com",
            "password": "password123",
        })
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 10  # Verificar que es un token real

    def test_login_credenciales_incorrectas_retorna_401(self, client):
        """Credenciales incorrectas deben retornar 401 Unauthorized."""
        res = client.post("/auth/login", json={
            "email": "noexiste@test.com",
            "password": "wrongpass",
        })
        assert res.status_code == 401


class TestIngredientesEndpoints:
    """Pruebas para los endpoints de ingredientes (requieren autenticación)."""

    def _get_headers(self, client):
        """Helper: registra y autentica un usuario, retorna headers."""
        client.post("/auth/register", json={
            "nombre": "Ing User",
            "email": "ing_user@test.com",
            "password": "password123",
        })
        res = client.post("/auth/login", json={
            "email": "ing_user@test.com",
            "password": "password123",
        })
        token = res.json().get("access_token", "")
        return {"Authorization": f"Bearer {token}"}

    def test_listar_ingredientes_sin_token_retorna_401(self, client):
        """
        GET /ingredientes/ sin Bearer token debe retornar 401.
        Verifica que el endpoint está protegido correctamente.
        """
        res = client.get("/ingredientes/")
        assert res.status_code == 401

    def test_crear_ingrediente_autenticado(self, client):
        """
        POST /ingredientes/ autenticado con datos válidos
        debe retornar 201 y el ingrediente creado.
        """
        headers = self._get_headers(client)
        payload = {"nombre": "arroz", "cantidad": 1.0, "unidad": "kg"}
        res = client.post("/ingredientes/", json=payload, headers=headers)
        assert res.status_code == 201
        data = res.json()
        assert data["nombre"] == "arroz"
        assert data["cantidad"] == 1.0
        assert data["unidad"] == "kg"

    def test_listar_ingredientes_autenticado(self, client):
        """
        GET /ingredientes/ autenticado debe retornar 200
        y una lista (posiblemente vacía) de ingredientes del usuario.
        """
        headers = self._get_headers(client)
        res = client.get("/ingredientes/", headers=headers)
        assert res.status_code == 200
        assert isinstance(res.json(), list)

    def test_crear_ingrediente_cantidad_invalida_retorna_422(self, client):
        """Cantidad negativa debe retornar 422 Unprocessable Entity."""
        headers = self._get_headers(client)
        payload = {"nombre": "sal", "cantidad": -1.0, "unidad": "pizca"}
        res = client.post("/ingredientes/", json=payload, headers=headers)
        assert res.status_code == 422


class TestRecetasEndpoints:
    """Pruebas para los endpoints de recetas."""

    def _get_headers(self, client, email="receta_user@test.com"):
        client.post("/auth/register", json={
            "nombre": "Receta User",
            "email": email,
            "password": "password123",
        })
        res = client.post("/auth/login", json={
            "email": email, "password": "password123",
        })
        token = res.json().get("access_token", "")
        return {"Authorization": f"Bearer {token}"}

    def test_generar_receta_sin_ingredientes_retorna_400(self, client):
        """
        POST /recetas/generar con inventario vacío debe retornar 400.
        Garantiza que no se hace una llamada innecesaria al LLM.
        """
        headers = self._get_headers(client, email="receta_vacia@test.com")
        res = client.post("/recetas/generar", headers=headers)
        assert res.status_code == 400
        assert "vacío" in res.json()["detail"].lower()

    def test_health_check_retorna_ok(self, client):
        """GET /health debe retornar status 'ok' y código 200."""
        res = client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
