"""
Fixtures compartilhadas para toda a suíte de testes.

Configura:
  - Banco de dados in-memory (SQLite) com StaticPool (sem artefatos no disco).
  - Override da dependency `get_db` no FastAPI.
  - TestClient pronto para uso (rate limiter desabilitado).
  - TestClient com rate limiter ativo para testes de 429.
  - Helpers para criar usuário e obter token JWT.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.rate_limit import limiter

# SQLite em memória com StaticPool — garante que todas as conexões
# compartilham o mesmo banco in-memory (sem isso, cada conexão
# teria um DB separado e isolado).
_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(_engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    """Habilitar suporte a foreign keys no SQLite (desabilitado por padrão)."""
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


_TestingSessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)

# Dados padrão para testes.
TEST_USER_NAME = "Test User"
TEST_USER_EMAIL = "test@example.com"
TEST_USER_PASSWORD = "Senh@F0rte1"


def _override_get_db():
    """Dependency override: usa o banco de testes in-memory."""
    db = _TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _setup_database():
    """Cria as tabelas antes de cada teste e limpa depois."""
    Base.metadata.create_all(bind=_engine)
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=_engine)


@pytest.fixture()
def db_session() -> Session:
    """Retorna uma sessão do banco de testes."""
    session = _TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client() -> TestClient:
    """TestClient com rate limiter desabilitado (testes funcionais)."""
    limiter.enabled = False
    with TestClient(app) as c:
        yield c
    limiter.enabled = True


@pytest.fixture()
def client_with_rate_limit() -> TestClient:
    """TestClient com rate limiter ativo (testes de 429)."""
    limiter.enabled = True
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def created_user(client: TestClient) -> dict:
    """Cria um usuário de teste e retorna os dados da resposta."""
    response = client.post(
        "/users",
        json={
            "nome": TEST_USER_NAME,
            "email": TEST_USER_EMAIL,
            "senha": TEST_USER_PASSWORD,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def auth_headers(client: TestClient, created_user: dict) -> dict:
    """Faz login e retorna headers com Bearer token."""
    response = client.post(
        "/auth/login",
        data={
            "username": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
        },
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
