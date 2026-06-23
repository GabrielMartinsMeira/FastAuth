"""
Camada de acesso a dados (Repository) para a entidade Usuário.

Encapsula todas as queries SQLAlchemy, isolando a lógica de
persistência da lógica de negócio (Separation of Concerns).

A classe recebe a Session via construtor (Composition Over Inheritance),
permitindo fácil testabilidade e baixo acoplamento.
"""

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.users.models import User


class UserRepository:
    """Repositório responsável pelo acesso a dados de Usuário."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_all(self, skip: int = 0, limit: int = 20) -> list[User]:
        """
        Retorna uma página de usuários cadastrados.

        Args:
            skip: número de registros a pular (offset).
            limit: número máximo de registros a retornar.
        """
        statement = select(User).order_by(User.id).offset(skip).limit(limit)
        return list(self._db.scalars(statement).all())

    def count(self) -> int:
        """Retorna o total de usuários cadastrados."""
        statement = select(func.count()).select_from(User)
        return self._db.scalar(statement) or 0

    def get_by_id(self, user_id: int) -> User | None:
        """Busca um usuário pelo ID. Retorna None se não encontrado."""
        return self._db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Busca um usuário pelo e-mail. Retorna None se não encontrado."""
        statement = select(User).where(User.email == email)
        return self._db.scalars(statement).first()

    def create(self, user: User) -> User:
        """Persiste um novo usuário no banco de dados."""
        self._db.add(user)
        self._db.commit()
        self._db.refresh(user)
        return user

    def update(self, user: User) -> User:
        """Atualiza um usuário existente (commit das mudanças em memória)."""
        self._db.commit()
        self._db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        """Remove um usuário do banco de dados."""
        self._db.delete(user)
        self._db.commit()
