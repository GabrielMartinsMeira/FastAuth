"""
Camada de serviço (Business Logic) para a entidade Usuário.

Contém as regras de negócio: validação de duplicidade de e-mail,
hashing de senha, e lançamento de exceções de domínio.

Segue Law of Demeter: o Service conversa apenas com o Repository,
nunca acessando o banco diretamente.

O Service é desacoplado do framework HTTP — lança exceções de
domínio (UserNotFoundError, DuplicateEmailError) que são
traduzidas para respostas HTTP na camada de roteamento.

O CryptContext é injetado via construtor para permitir
testabilidade (mock do hasher nos testes unitários).
"""

from datetime import datetime, timezone

from passlib.context import CryptContext

from app.users.exceptions import (
    DuplicateEmailError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserUpdate


class UserService:
    """Serviço que orquestra as operações de negócio sobre Usuários."""

    def __init__(
        self,
        repository: UserRepository,
        pwd_context: CryptContext,
    ) -> None:
        self._repository = repository
        self._pwd_context = pwd_context

    def list_users(self, skip: int = 0, limit: int = 20) -> list[User]:
        """
        Retorna uma página de usuários.

        Args:
            skip: registros a pular (offset).
            limit: máximo de registros por página.
        """
        return self._repository.get_all(skip=skip, limit=limit)

    def count_users(self) -> int:
        """Retorna o total de usuários cadastrados."""
        return self._repository.count()

    def get_user(self, user_id: int) -> User:
        """
        Busca um usuário por ID.

        Raises:
            UserNotFoundError: se o usuário não for encontrado.
        """
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    def create_user(self, data: UserCreate) -> User:
        """
        Cria um novo usuário.

        Raises:
            DuplicateEmailError: se o e-mail já estiver cadastrado.
        """
        existing = self._repository.get_by_email(data.email)
        if existing is not None:
            raise DuplicateEmailError(data.email)

        user = User(
            nome=data.nome,
            email=data.email,
            senha_hash=self._pwd_context.hash(data.senha),
        )
        return self._repository.create(user)

    def update_user(self, user_id: int, data: UserUpdate) -> User:
        """
        Atualiza parcialmente um usuário existente.

        Apenas os campos fornecidos (não-None) são atualizados.
        O campo `data_criacao` permanece imutável; somente
        `data_atualizacao` é atualizado com o timestamp UTC corrente.

        Raises:
            UserNotFoundError: se o usuário não for encontrado.
            DuplicateEmailError: se o novo e-mail já estiver em uso por outro usuário.
        """
        user = self.get_user(user_id)

        if data.email is not None and data.email != user.email:
            existing = self._repository.get_by_email(data.email)
            if existing is not None:
                raise DuplicateEmailError(data.email)
            user.email = data.email

        if data.nome is not None:
            user.nome = data.nome

        if data.senha is not None:
            user.senha_hash = self._pwd_context.hash(data.senha)

        # data_criacao permanece imutável; apenas data_atualizacao é atualizada.
        user.data_atualizacao = datetime.now(timezone.utc)

        return self._repository.update(user)

    def delete_user(self, user_id: int) -> None:
        """
        Remove um usuário.

        Raises:
            UserNotFoundError: se o usuário não for encontrado.
        """
        user = self.get_user(user_id)
        self._repository.delete(user)

    def authenticate(self, email: str, password: str) -> User:
        """
        Autentica um usuário por e-mail e senha.

        Raises:
            InvalidCredentialsError: se o e-mail não existir ou a senha estiver errada.
        """
        user = self._repository.get_by_email(email)
        if user is None:
            raise InvalidCredentialsError()
        if not self._pwd_context.verify(password, user.senha_hash):
            raise InvalidCredentialsError()
        return user
