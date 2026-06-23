"""
Testes negativos de rate limiting.

Verifica que o rate limiter retorna HTTP 429 (Too Many Requests)
quando os limites por IP são excedidos nos endpoints:
  - POST /users: 3 por minuto
  - POST /auth/login: 5 por minuto
  - POST /auth/refresh: 10 por minuto

Utiliza a fixture `client_with_rate_limit` que mantém o rate
limiter ativo (diferente do `client` padrão que o desabilita).
"""

from fastapi.testclient import TestClient


class TestRateLimitUsers:
    """Testes de rate limiting no endpoint POST /users."""

    def test_create_user_rate_limit_blocks_after_3(self, client_with_rate_limit: TestClient):
        """Deve retornar 429 após 3 criações de usuário no mesmo minuto."""
        for i in range(3):
            response = client_with_rate_limit.post(
                "/users",
                json={
                    "nome": f"User {i}",
                    "email": f"user{i}@test.com",
                    "senha": "Senh@F0rte1",
                },
            )
            # As 3 primeiras podem ser 201 ou 422 (não importa o resultado funcional).
            assert response.status_code in (201, 422, 409)

        # A 4ª requisição deve ser bloqueada.
        response = client_with_rate_limit.post(
            "/users",
            json={
                "nome": "Blocked",
                "email": "blocked@test.com",
                "senha": "Senh@F0rte1",
            },
        )
        assert response.status_code == 429


class TestRateLimitLogin:
    """Testes de rate limiting no endpoint POST /auth/login."""

    def test_login_rate_limit_blocks_after_5(self, client_with_rate_limit: TestClient):
        """Deve retornar 429 após 5 tentativas de login no mesmo minuto."""
        # Criar um usuário primeiro (usa 1 request no rate limit de /users).
        client_with_rate_limit.post(
            "/users",
            json={
                "nome": "Rate Test",
                "email": "rate@test.com",
                "senha": "Senh@F0rte1",
            },
        )

        for i in range(5):
            response = client_with_rate_limit.post(
                "/auth/login",
                data={"username": "rate@test.com", "password": "Senh@F0rte1"},
            )
            # As 5 primeiras devem passar (200 ou 401 não importa).
            assert response.status_code in (200, 401)

        # A 6ª tentativa deve ser bloqueada.
        response = client_with_rate_limit.post(
            "/auth/login",
            data={"username": "rate@test.com", "password": "Senh@F0rte1"},
        )
        assert response.status_code == 429
