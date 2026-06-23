"""
Model SQLAlchemy para a entidade Usuário.

Define a estrutura da tabela `users` no banco de dados SQLite,
incluindo todos os campos solicitados: ID, Nome, E-mail e Data de criação.
"""

from datetime import datetime, timezone

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class User(Base):
    """Representação da tabela `users` no banco de dados."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    data_criacao: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    data_atualizacao: Mapped[datetime | None] = mapped_column(
        default=None,
        nullable=True,
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, nome='{self.nome}', email='{self.email}')>"
