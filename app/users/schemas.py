"""
Schemas Pydantic para validação e serialização de dados de Usuário.

Segue o princípio ISP (Interface Segregation): cada schema expõe
apenas os campos necessários para o seu contexto de uso.

Inclui validação de força de senha: mínimo 8 caracteres,
pelo menos 1 maiúscula, 1 minúscula, 1 número e 1 especial.
"""

import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_serializer, field_validator


def _validate_password_strength(password: str) -> str:
    """
    Valida a força de uma senha.

    Regras:
      - Mínimo 8 caracteres (validado pelo Field).
      - Pelo menos 1 letra maiúscula.
      - Pelo menos 1 letra minúscula.
      - Pelo menos 1 número.
      - Pelo menos 1 caractere especial.

    Raises:
        ValueError: se a senha não atender alguma regra.
    """
    if not re.search(r"[A-Z]", password):
        raise ValueError("A senha deve conter pelo menos uma letra maiúscula.")
    if not re.search(r"[a-z]", password):
        raise ValueError("A senha deve conter pelo menos uma letra minúscula.")
    if not re.search(r"[0-9]", password):
        raise ValueError("A senha deve conter pelo menos um número.")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\;'/~`]", password):
        raise ValueError("A senha deve conter pelo menos um caractere especial (!@#$%...).")
    return password


class UserCreate(BaseModel):
    """Schema para criação de um novo usuário."""

    nome: str = Field(..., min_length=1, max_length=100, examples=["João Silva"])
    email: EmailStr = Field(..., examples=["joao@email.com"])
    senha: str = Field(..., min_length=8, max_length=128, examples=["Senha@123"])

    @field_validator("senha")
    @classmethod
    def validate_senha(cls, v: str) -> str:
        """Valida a força da senha na criação."""
        return _validate_password_strength(v)


class UserUpdate(BaseModel):
    """
    Schema para atualização parcial de um usuário.

    Todos os campos são opcionais — o cliente envia apenas
    os campos que deseja alterar.
    """

    nome: str | None = Field(None, min_length=1, max_length=100, examples=["Maria Souza"])
    email: EmailStr | None = Field(None, examples=["maria@email.com"])
    senha: str | None = Field(None, min_length=8, max_length=128, examples=["NovaSenha@456"])

    @field_validator("senha")
    @classmethod
    def validate_senha(cls, v: str | None) -> str | None:
        """Valida a força da senha na atualização (somente se fornecida)."""
        if v is None:
            return v
        return _validate_password_strength(v)


class UserResponse(BaseModel):
    """
    Schema de resposta — nunca expõe a senha.

    Segue o princípio de menor privilégio: o cliente recebe
    apenas os dados que precisa visualizar.

    Datas armazenadas em UTC são formatadas para exibição
    no padrão dd/mm/aaaa - hh:mm:ss.
    """

    id: int
    nome: str
    email: str
    data_criacao: datetime
    data_atualizacao: datetime | None = None

    @field_serializer("data_criacao", "data_atualizacao")
    def serialize_datetime(self, dt: datetime | None, _info) -> str | None:
        if dt is None:
            return None
        return dt.strftime("%d/%m/%Y - %H:%M:%S")

    model_config = {"from_attributes": True}
