"""
Testes de integração para os endpoints de /users.

Utiliza TestClient do FastAPI com banco de dados de teste,
validando o fluxo completo: HTTP → Router → Service → Repository → DB.

Cobertura:
  - POST /users (criação, duplicado, senha fraca)
  - GET /users (paginação)
  - GET /users/{id} (encontrado, não encontrado)
  - PUT /users/{id} (atualização parcial)
  - DELETE /users/{id}
"""

from fastapi.testclient import TestClient


# ==================== POST /users ====================


class TestCreateUserEndpoint:
    """Testes de integração para criação de usuário."""

    def test_create_user_returns_201(self, client: TestClient):
        """Deve criar usuário e retornar 201 com dados (sem senha)."""
        response = client.post(
            "/users",
            json={
                "nome": "Maria",
                "email": "maria@test.com",
                "senha": "Senh@F0rte1",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["nome"] == "Maria"
        assert data["email"] == "maria@test.com"
        assert "senha" not in data
        assert "senha_hash" not in data
        assert data["id"] is not None

    def test_create_user_duplicate_returns_409(self, client: TestClient, created_user):
        """Deve retornar 409 quando e-mail já existe."""
        response = client.post(
            "/users",
            json={
                "nome": "Outro",
                "email": "test@example.com",  # mesmo e-mail do created_user
                "senha": "Senh@F0rte1",
            },
        )
        assert response.status_code == 409

    def test_create_user_weak_password_returns_422(self, client: TestClient):
        """Deve retornar 422 quando senha é fraca."""
        response = client.post(
            "/users",
            json={
                "nome": "Fraco",
                "email": "fraco@test.com",
                "senha": "abc",  # sem maiúscula, número, especial e curta
            },
        )
        assert response.status_code == 422


# ==================== GET /users ====================


class TestListUsersEndpoint:
    """Testes de integração para listagem de usuários."""

    def test_list_users_returns_paginated(self, client: TestClient, auth_headers):
        """Deve retornar lista paginada com total, skip e limit."""
        response = client.get("/users?skip=0&limit=10", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "skip" in data
        assert "limit" in data
        assert "usuarios" in data
        assert data["total"] >= 1

    def test_list_users_without_auth_returns_401(self, client: TestClient):
        """Deve retornar 401 sem token de autenticação."""
        response = client.get("/users")
        assert response.status_code == 401


# ==================== GET /users/{id} ====================


class TestGetUserEndpoint:
    """Testes de integração para busca de usuário por ID."""

    def test_get_user_returns_200(self, client: TestClient, auth_headers, created_user):
        """Deve retornar o usuário pelo ID."""
        user_id = created_user["id"]
        response = client.get(f"/users/{user_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == user_id

    def test_get_user_not_found_returns_404(self, client: TestClient, auth_headers):
        """Deve retornar 404 para ID inexistente."""
        response = client.get("/users/9999", headers=auth_headers)
        assert response.status_code == 404


# ==================== PUT /users/{id} ====================


class TestUpdateUserEndpoint:
    """Testes de integração para atualização de usuário."""

    def test_update_user_nome_returns_200(self, client: TestClient, auth_headers, created_user):
        """Deve atualizar o nome e retornar 200."""
        user_id = created_user["id"]
        response = client.put(
            f"/users/{user_id}",
            json={"nome": "Nome Atualizado"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["nome"] == "Nome Atualizado"
        assert response.json()["data_atualizacao"] is not None

    def test_update_user_not_found_returns_404(self, client: TestClient, auth_headers):
        """Deve retornar 404 para ID inexistente."""
        response = client.put(
            "/users/9999",
            json={"nome": "Nada"},
            headers=auth_headers,
        )
        assert response.status_code == 404


# ==================== DELETE /users/{id} ====================


class TestDeleteUserEndpoint:
    """Testes de integração para exclusão de usuário."""

    def test_delete_user_returns_204(self, client: TestClient):
        """Deve excluir o usuário e retornar 204."""
        # Criar dois usuários: um para autenticar, outro para deletar.
        client.post(
            "/users",
            json={"nome": "Admin", "email": "admin@test.com", "senha": "Admin@F0rte1"},
        )
        target = client.post(
            "/users",
            json={"nome": "ToDelete", "email": "delete@test.com", "senha": "Del@F0rte1"},
        ).json()

        # Autenticar como Admin.
        token = client.post(
            "/auth/login",
            data={"username": "admin@test.com", "password": "Admin@F0rte1"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Deletar o outro usuário.
        response = client.delete(f"/users/{target['id']}", headers=headers)
        assert response.status_code == 204

        # Verificar que foi removido.
        response = client.get(f"/users/{target['id']}", headers=headers)
        assert response.status_code == 404

    def test_delete_user_not_found_returns_404(self, client: TestClient, auth_headers):
        """Deve retornar 404 para ID inexistente."""
        response = client.delete("/users/9999", headers=auth_headers)
        assert response.status_code == 404
