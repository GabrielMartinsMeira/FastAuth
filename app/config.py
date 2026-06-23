"""
Configurações centralizadas da aplicação.

Utiliza Pydantic Settings para carregar variáveis de ambiente
do arquivo .env, garantindo tipagem e validação automática.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação carregadas do .env."""

    # Segurança JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 horas

    # Banco de dados
    DATABASE_URL: str = "sqlite:///./database.db"

    # CORS — origens permitidas (separadas por vírgula no .env)
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


# Instância singleton utilizada em toda a aplicação (DRY).
settings = Settings()
