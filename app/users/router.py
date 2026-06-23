"""
Rotas (endpoints) REST para operações CRUD de Usuários.

O router é responsável apenas por:
  1. Receber a requisição HTTP e validar os dados de entrada (via schemas).
  2. Delegar a lógica de negócio ao UserService.
  3. Traduzir exceções de domínio em respostas HTTP adequadas.
  4. Retornar a resposta HTTP.

Rate limiting:
  - POST /users (criação pública): 3 por minuto por IP (anti-spam).

Todas as rotas (exceto criação) são protegidas por autenticação JWT.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.security import get_current_user
from app.database.session import get_db
from app.rate_limit import limiter
from app.users.exceptions import DuplicateEmailError, UserNotFoundError
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserResponse, UserUpdate
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["Usuários"])

# Contexto de hashing — criado uma vez e injetado no service (testabilidade).
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _get_service(db: Session = Depends(get_db)) -> UserService:
    """Factory que monta o UserService com suas dependências (DIP)."""
    repository = UserRepository(db)
    return UserService(repository, _pwd_context)


class PaginatedUsersResponse(BaseModel):
    """Resposta paginada para listagem de usuários."""

    total: int
    skip: int
    limit: int
    usuarios: list[UserResponse]


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar usuário",
    description=(
        "Cria um novo usuário. Esta rota é pública (registro). "
        "Limitada a 3 criações por minuto por IP para prevenir spam."
    ),
)
@limiter.limit("3/minute")
def create_user(
    request: Request,
    data: UserCreate,
    service: UserService = Depends(_get_service),
) -> User:
    """Endpoint público com rate limiting para criação/registro de um novo usuário."""
    try:
        return service.create_user(data)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "",
    response_model=PaginatedUsersResponse,
    summary="Listar usuários",
    description="Retorna uma página de usuários cadastrados. Requer autenticação.",
)
def list_users(
    skip: int = Query(0, ge=0, description="Registros a pular (offset)"),
    limit: int = Query(20, ge=1, le=100, description="Máximo de registros por página"),
    service: UserService = Depends(_get_service),
    _current_user: User = Depends(get_current_user),
) -> dict:
    """Endpoint protegido que retorna uma página de usuários."""
    usuarios = service.list_users(skip=skip, limit=limit)
    total = service.count_users()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "usuarios": usuarios,
    }


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Buscar usuário por ID",
    description="Retorna os dados de um usuário específico. Requer autenticação.",
)
def get_user(
    user_id: int,
    service: UserService = Depends(_get_service),
    _current_user: User = Depends(get_current_user),
) -> User:
    """Endpoint protegido que busca um usuário pelo ID."""
    try:
        return service.get_user(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Atualizar usuário",
    description="Atualiza os dados de um usuário existente. Requer autenticação.",
)
def update_user(
    user_id: int,
    data: UserUpdate,
    service: UserService = Depends(_get_service),
    _current_user: User = Depends(get_current_user),
) -> User:
    """Endpoint protegido que atualiza parcialmente um usuário."""
    try:
        return service.update_user(user_id, data)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir usuário",
    description="Remove um usuário do sistema. Requer autenticação.",
)
def delete_user(
    user_id: int,
    service: UserService = Depends(_get_service),
    _current_user: User = Depends(get_current_user),
) -> None:
    """Endpoint protegido que exclui um usuário pelo ID."""
    try:
        service.delete_user(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
