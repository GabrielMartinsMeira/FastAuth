"""
Utilitários de segurança para autenticação JWT.

Responsável por:
  - Criação de tokens JWT de acesso (create_access_token).
  - Criação de tokens JWT de refresh (create_refresh_token).
  - Validação e decodificação de tokens (get_current_user).
  - Validação de tokens de refresh (validate_refresh_token).

Utiliza OAuth2PasswordBearer do FastAPI para integração
automática com o Swagger UI (botão "Authorize").
"""

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_db
from app.users.models import User
from app.users.repository import UserRepository

# O tokenUrl aponta para o endpoint de login para que o Swagger UI
# saiba onde buscar o token ao clicar em "Authorize".
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Gera um token JWT de acesso (curta duração).

    Args:
        data: payload do token (ex.: {"sub": "user_id"}).
        expires_delta: tempo de expiração customizado. Se None, usa o padrão da config.

    Returns:
        Token JWT codificado como string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict) -> str:
    """
    Gera um token JWT de refresh (longa duração).

    O refresh token permite obter um novo access token sem
    que o usuário precise informar credenciais novamente.

    Args:
        data: payload do token (ex.: {"sub": "user_id"}).

    Returns:
        Token JWT codificado como string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES
    )
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency que extrai e valida o usuário a partir de um access token JWT.

    Fluxo:
      1. Decodifica o token JWT.
      2. Verifica que o tipo é "access".
      3. Extrai o `sub` (subject) que contém o ID do usuário.
      4. Busca o usuário no banco de dados.
      5. Retorna o User ou levanta 401.

    Raises:
        HTTPException 401: se o token for inválido, expirado,
                           do tipo errado, ou o usuário não existir mais.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_type: str | None = payload.get("type")
        if token_type != "access":
            raise credentials_exception
        user_id_str: str | None = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    repository = UserRepository(db)
    user = repository.get_by_id(int(user_id_str))

    if user is None:
        raise credentials_exception

    return user


def validate_refresh_token(token: str, db: Session) -> User:
    """
    Valida um refresh token e retorna o usuário associado.

    Args:
        token: refresh token JWT.
        db: sessão do banco de dados.

    Raises:
        HTTPException 401: se o token for inválido, expirado,
                           do tipo errado, ou o usuário não existir mais.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_type: str | None = payload.get("type")
        if token_type != "refresh":
            raise credentials_exception
        user_id_str: str | None = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    repository = UserRepository(db)
    user = repository.get_by_id(int(user_id_str))

    if user is None:
        raise credentials_exception

    return user
