"""
Testes do fluxo de autenticação.

Cobertura:
  - Login com credenciais válidas (retorna access + refresh token)
  - Login com credenciais inválidas (401)
  - Acesso com token inválido (401)
  - Acesso com token expirado (401)
  - Refresh token (gera novos tokens)
  - Refresh token inválido (401)
  - Uso de refresh token como access token (401)
"""

from datetime import timedelta

from fastapi.testclient import TestClient
from jose import jwt

from app.auth.security import create_access_token
from app.config import settings


# ==================== LOGIN ====================


class TestLogin:
    """Testes para o endpoint POST /auth/login."""

    def test_login_success(self, client: TestClient, created_user):
        """Deve retornar access_token e refresh_token."""
        response = client.post(
            "/auth/login",
            data={
                "username": "test@example.com",
                "password": "Senh@F0rte1",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client: TestClient, created_user):
        """Deve retornar 401 com senha errada."""
        response = client.post(
            "/auth/login",
            data={
                "username": "test@example.com",
                "password": "SenhaErrada@1",
            },
        )
        assert response.status_code == 401

    def test_login_nonexistent_email(self, client: TestClient):
        """Deve retornar 401 com e-mail inexistente."""
        response = client.post(
            "/auth/login",
            data={
                "username": "naoexiste@test.com",
                "password": "Senh@F0rte1",
            },
        )
        assert response.status_code == 401


# ==================== TOKEN VALIDATION ====================


class TestTokenValidation:
    """Testes para validação de tokens JWT."""

    def test_invalid_token_returns_401(self, client: TestClient):
        """Deve retornar 401 com token inválido."""
        response = client.get(
            "/users",
            headers={"Authorization": "Bearer token_invalido_qualquer"},
        )
        assert response.status_code == 401

    def test_expired_token_returns_401(self, client: TestClient, created_user):
        """Deve retornar 401 com token expirado."""
        # Criar token com expiração no passado.
        expired_token = create_access_token(
            data={"sub": str(created_user["id"])},
            expires_delta=timedelta(seconds=-1),
        )
        response = client.get(
            "/users",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert response.status_code == 401

    def test_no_token_returns_401(self, client: TestClient):
        """Deve retornar 401 sem header Authorization."""
        response = client.get("/users")
        assert response.status_code == 401

    def test_refresh_token_as_access_returns_401(self, client: TestClient, created_user):
        """Deve retornar 401 ao usar refresh token como access token."""
        # Login para obter refresh token.
        login_resp = client.post(
            "/auth/login",
            data={
                "username": "test@example.com",
                "password": "Senh@F0rte1",
            },
        )
        refresh_token = login_resp.json()["refresh_token"]

        # Tentar usar refresh token como access token.
        response = client.get(
            "/users",
            headers={"Authorization": f"Bearer {refresh_token}"},
        )
        assert response.status_code == 401


# ==================== REFRESH ====================


class TestRefreshToken:
    """Testes para o endpoint POST /auth/refresh."""

    def test_refresh_success(self, client: TestClient, created_user):
        """Deve retornar novos tokens com refresh token válido."""
        # Login.
        login_resp = client.post(
            "/auth/login",
            data={
                "username": "test@example.com",
                "password": "Senh@F0rte1",
            },
        )
        refresh_token = login_resp.json()["refresh_token"]

        # Refresh.
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_invalid_token_returns_401(self, client: TestClient):
        """Deve retornar 401 com refresh token inválido."""
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": "token_invalido"},
        )
        assert response.status_code == 401

    def test_refresh_with_access_token_returns_401(self, client: TestClient, created_user):
        """Deve retornar 401 ao usar access token no endpoint de refresh."""
        login_resp = client.post(
            "/auth/login",
            data={
                "username": "test@example.com",
                "password": "Senh@F0rte1",
            },
        )
        access_token = login_resp.json()["access_token"]

        response = client.post(
            "/auth/refresh",
            json={"refresh_token": access_token},
        )
        assert response.status_code == 401
