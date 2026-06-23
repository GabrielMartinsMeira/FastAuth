"""
Exceções de domínio para a entidade Usuário.

Exceções desacopladas do framework HTTP — a camada de serviço
lança exceções de negócio puras, e a camada de roteamento
(router) as traduz para respostas HTTP adequadas.

Isso garante Separation of Concerns: o Service não conhece
HTTP, apenas regras de negócio.
"""


class UserNotFoundError(Exception):
    """Lançada quando um usuário não é encontrado pelo ID."""

    def __init__(self, user_id: int) -> None:
        self.user_id = user_id
        super().__init__(f"Usuário com ID {user_id} não encontrado.")


class DuplicateEmailError(Exception):
    """Lançada quando um e-mail já está cadastrado no sistema."""

    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"O e-mail '{email}' já está cadastrado.")


class InvalidCredentialsError(Exception):
    """Lançada quando as credenciais de autenticação são inválidas."""

    def __init__(self) -> None:
        super().__init__("E-mail ou senha incorretos.")
