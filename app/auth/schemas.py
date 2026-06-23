"""
Schemas Pydantic para autenticação.

Schemas dedicados à resposta de token e refresh,
mantendo a separação de concerns em relação aos schemas de usuário.
"""

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """Resposta contendo tokens JWT de acesso e refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """Dados de entrada para renovação de token."""

    refresh_token: str = Field(..., description="Token de refresh JWT válido")
