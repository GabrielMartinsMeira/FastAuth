"""
Entry point da aplicação FastAPI.

Responsável por:
  - Instanciar o app FastAPI com metadados da API.
  - Configurar CORS para segurança de origens cruzadas.
  - Configurar rate limiting contra abuso de endpoints.
  - Registrar os routers (auth, users e predictions).
  - Criar as tabelas do banco de dados no startup via lifespan.
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.auth.router import router as auth_router
from app.config import settings
from app.database.base import Base
from app.database.session import engine
from app.rate_limit import limiter
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Gerencia o ciclo de vida da aplicação.

    No startup: cria todas as tabelas no banco de dados (se não existirem).
    No shutdown: não há ações necessárias para SQLite.
    """
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="API de Usuários",
    description=(
        "API RESTful para gerenciamento de usuários com autenticação JWT. "
        "Desenvolvida com FastAPI, SQLAlchemy e SQLite."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ---- CORS ----
# Define quais origens podem acessar a API.
# Em produção, restrinja para os domínios do seu frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

# ---- Rate Limiting ----
# Protege endpoints sensíveis contra abuso (brute force, DDoS).
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Registro dos routers — cada módulo gerencia suas próprias rotas.
app.include_router(auth_router)
app.include_router(users_router)


@app.get("/", tags=["Health Check"], summary="Verificar status da API")
def health_check() -> dict:
    """Endpoint de health check para verificar se a API está online."""
    return {"status": status.HTTP_200_OK, "message": "API de Usuários está funcionando."}
