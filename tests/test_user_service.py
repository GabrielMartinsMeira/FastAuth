"""
Testes unitários para o UserService.

Testa a lógica de negócio isoladamente, mockando o
UserRepository e o CryptContext (injeção de dependências).

Cobertura:
  - create_user (sucesso + e-mail duplicado)
  - get_user (sucesso + não encontrado)
  - list_users + count_users
  - update_user (sucesso + e-mail duplicado + não encontrado)
  - delete_user (sucesso + não encontrado)
  - authenticate (sucesso + e-mail inexistente + senha errada)
"""

from unittest.mock import MagicMock, patch

import pytest

from app.users.exceptions import (
    DuplicateEmailError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from app.users.models import User
from app.users.schemas import UserCreate, UserUpdate
from app.users.service import UserService


@pytest.fixture()
def mock_repository():
    """Mock do UserRepository."""
    return MagicMock()


@pytest.fixture()
def mock_pwd_context():
    """Mock do CryptContext (hasher de senhas)."""
    ctx = MagicMock()
    ctx.hash.return_value = "hashed_password"
    ctx.verify.return_value = True
    return ctx


@pytest.fixture()
def service(mock_repository, mock_pwd_context):
    """UserService com dependências mockadas."""
    return UserService(mock_repository, mock_pwd_context)


@pytest.fixture()
def sample_user():
    """Usuário de exemplo para testes."""
    user = User(nome="João", email="joao@test.com", senha_hash="hashed_password")
    user.id = 1
    return user


# ==================== CREATE ====================


class TestCreateUser:
    """Testes para UserService.create_user."""

    def test_create_user_success(self, service, mock_repository):
        """Deve criar usuário quando e-mail é único."""
        mock_repository.get_by_email.return_value = None
        mock_repository.create.side_effect = lambda u: u

        data = UserCreate(nome="João", email="joao@test.com", senha="Senh@F0rte1")
        user = service.create_user(data)

        assert user.nome == "João"
        assert user.email == "joao@test.com"
        assert user.senha_hash == "hashed_password"
        mock_repository.create.assert_called_once()

    def test_create_user_duplicate_email_raises(self, service, mock_repository, sample_user):
        """Deve lançar DuplicateEmailError quando e-mail já existe."""
        mock_repository.get_by_email.return_value = sample_user

        data = UserCreate(nome="Outro", email="joao@test.com", senha="Senh@F0rte1")

        with pytest.raises(DuplicateEmailError):
            service.create_user(data)

        mock_repository.create.assert_not_called()


# ==================== GET ====================


class TestGetUser:
    """Testes para UserService.get_user."""

    def test_get_user_success(self, service, mock_repository, sample_user):
        """Deve retornar usuário quando existe."""
        mock_repository.get_by_id.return_value = sample_user

        user = service.get_user(1)

        assert user.id == 1
        assert user.nome == "João"

    def test_get_user_not_found_raises(self, service, mock_repository):
        """Deve lançar UserNotFoundError quando não existe."""
        mock_repository.get_by_id.return_value = None

        with pytest.raises(UserNotFoundError):
            service.get_user(999)


# ==================== LIST ====================


class TestListUsers:
    """Testes para UserService.list_users e count_users."""

    def test_list_users_with_pagination(self, service, mock_repository, sample_user):
        """Deve passar skip/limit para o repository."""
        mock_repository.get_all.return_value = [sample_user]

        result = service.list_users(skip=5, limit=10)

        assert len(result) == 1
        mock_repository.get_all.assert_called_once_with(skip=5, limit=10)

    def test_count_users(self, service, mock_repository):
        """Deve retornar a contagem do repository."""
        mock_repository.count.return_value = 42

        assert service.count_users() == 42


# ==================== UPDATE ====================


class TestUpdateUser:
    """Testes para UserService.update_user."""

    def test_update_user_nome(self, service, mock_repository, sample_user):
        """Deve atualizar apenas o nome sem tocar no e-mail."""
        mock_repository.get_by_id.return_value = sample_user
        mock_repository.update.side_effect = lambda u: u

        data = UserUpdate(nome="João Atualizado")
        user = service.update_user(1, data)

        assert user.nome == "João Atualizado"
        assert user.data_atualizacao is not None

    def test_update_user_email_duplicate_raises(self, service, mock_repository, sample_user):
        """Deve lançar DuplicateEmailError ao tentar e-mail já usado."""
        other_user = User(nome="Outro", email="outro@test.com", senha_hash="hash")
        other_user.id = 2

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.get_by_email.return_value = other_user

        data = UserUpdate(email="outro@test.com")

        with pytest.raises(DuplicateEmailError):
            service.update_user(1, data)

    def test_update_user_not_found_raises(self, service, mock_repository):
        """Deve lançar UserNotFoundError se o ID não existir."""
        mock_repository.get_by_id.return_value = None

        data = UserUpdate(nome="Novo Nome")

        with pytest.raises(UserNotFoundError):
            service.update_user(999, data)

    def test_update_user_password(self, service, mock_repository, mock_pwd_context, sample_user):
        """Deve fazer hash da nova senha ao atualizar."""
        mock_repository.get_by_id.return_value = sample_user
        mock_repository.update.side_effect = lambda u: u

        data = UserUpdate(senha="NovaSenha@123")
        service.update_user(1, data)

        mock_pwd_context.hash.assert_called_with("NovaSenha@123")


# ==================== DELETE ====================


class TestDeleteUser:
    """Testes para UserService.delete_user."""

    def test_delete_user_success(self, service, mock_repository, sample_user):
        """Deve deletar quando o usuário existe."""
        mock_repository.get_by_id.return_value = sample_user

        service.delete_user(1)

        mock_repository.delete.assert_called_once_with(sample_user)

    def test_delete_user_not_found_raises(self, service, mock_repository):
        """Deve lançar UserNotFoundError se o ID não existir."""
        mock_repository.get_by_id.return_value = None

        with pytest.raises(UserNotFoundError):
            service.delete_user(999)


# ==================== AUTHENTICATE ====================


class TestAuthenticate:
    """Testes para UserService.authenticate."""

    def test_authenticate_success(self, service, mock_repository, mock_pwd_context, sample_user):
        """Deve retornar o usuário quando credenciais são válidas."""
        mock_repository.get_by_email.return_value = sample_user
        mock_pwd_context.verify.return_value = True

        user = service.authenticate("joao@test.com", "senha_correta")

        assert user.id == 1

    def test_authenticate_wrong_email_raises(self, service, mock_repository):
        """Deve lançar InvalidCredentialsError quando e-mail não existe."""
        mock_repository.get_by_email.return_value = None

        with pytest.raises(InvalidCredentialsError):
            service.authenticate("inexistente@test.com", "qualquer")

    def test_authenticate_wrong_password_raises(self, service, mock_repository, mock_pwd_context, sample_user):
        """Deve lançar InvalidCredentialsError quando senha está errada."""
        mock_repository.get_by_email.return_value = sample_user
        mock_pwd_context.verify.return_value = False

        with pytest.raises(InvalidCredentialsError):
            service.authenticate("joao@test.com", "senha_errada")
