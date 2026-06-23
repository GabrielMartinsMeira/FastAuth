"""
Base declarativa do SQLAlchemy.

Todas as models do projeto devem herdar desta Base para que
o SQLAlchemy consiga gerenciar o mapeamento objeto-relacional.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Classe base para todos os models SQLAlchemy do projeto."""

    pass
