"""
Rotas de autenticação.

Endpoints de login e refresh de token JWT.
Utiliza OAuth2PasswordRequestForm para compatibilidade com o
Swagger UI (botão "Authorize" funciona nativamente).

Segue o mesmo padrão de factory (_get_service) do módulo de
usuários para manter consistência arquitetural.

Rate limiting:
  - Login: 5 tentativas por minuto por IP (anti brute-force).
  - Refresh: 10 por minuto por IP.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.auth.schemas import RefreshTokenRequest, TokenResponse
from app.auth.security import (
    create_access_token,
    create_refresh_token,
    validate_refresh_token,
)
from app.database.session import get_db
from app.rate_limit import limiter
from app.users.exceptions import InvalidCredentialsError
from app.users.repository import UserRepository
from app.users.service import UserService

router = APIRouter(prefix="/auth", tags=["Autenticação"])

# Contexto de hashing — mesmo algoritmo utilizado pelo módulo de usuários.
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _get_service(db: Session = Depends(get_db)) -> UserService:
    """Factory que monta o UserService com suas dependências (DIP)."""
    repository = UserRepository(db)
    return UserService(repository, _pwd_context)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Autenticar usuário",
    description=(
        "Recebe e-mail e senha, valida as credenciais e retorna tokens JWT "
        "(access + refresh). Limitado a 5 tentativas por minuto por IP."
    ),
)
@limiter.limit("5/minute")
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: UserService = Depends(_get_service),
) -> TokenResponse:
    """
    Endpoint de login com rate limiting.

    Utiliza OAuth2PasswordRequestForm para que o Swagger UI
    apresente o formulário padrão de autenticação.
    O campo `username` do form é tratado como e-mail.

    Retorna um par de tokens:
      - access_token: curta duração (30 min por padrão).
      - refresh_token: longa duração (24h por padrão).
    """
    try:
        user = service.authenticate(
            email=form_data.username,
            password=form_data.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = {"sub": str(user.id)}

    return TokenResponse(
        access_token=create_access_token(data=token_data),
        refresh_token=create_refresh_token(data=token_data),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar tokens",
    description=(
        "Recebe um refresh token válido e retorna um novo par de tokens "
        "(access + refresh). Limitado a 10 requisições por minuto por IP."
    ),
)
@limiter.limit("10/minute")
def refresh(
    request: Request,
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Endpoint de refresh token.

    Permite obter novos tokens sem informar credenciais novamente,
    desde que o refresh token ainda esteja válido.
    """
    user = validate_refresh_token(body.refresh_token, db)

    token_data = {"sub": str(user.id)}

    return TokenResponse(
        access_token=create_access_token(data=token_data),
        refresh_token=create_refresh_token(data=token_data),
    )
