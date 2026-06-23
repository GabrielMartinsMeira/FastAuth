"""
Gerenciamento de sessão e conexão com o banco de dados.

Responsável por criar o engine SQLAlchemy, configurar o SessionLocal
e fornecer a dependência `get_db` para injeção nos endpoints.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

# Para SQLite é necessário desabilitar o check de same thread
# pois o FastAPI usa múltiplas threads via async.
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency que fornece uma sessão do banco de dados.

    A sessão é automaticamente fechada ao final da requisição,
    garantindo que não haja vazamento de conexões.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
