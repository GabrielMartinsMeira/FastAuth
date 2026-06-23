# ============================================================
# Dockerfile — API FastAPI (CRUD Usuários)
#
# Multi-stage build:
#   Stage 1 (builder): Instala dependências.
#   Stage 2 (runtime): Imagem mínima com apenas o necessário
#                      para executar a API.
#
# Segurança: roda como usuário não-root (appuser).
#
# Build:  docker build -t api-usuarios .
# Run:    docker run -p 8000:8000 -e SECRET_KEY=... api-usuarios
# ============================================================

# ==================== STAGE 1: Builder ====================
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Instalar dependências em diretório isolado
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Copiar código
COPY . .
ENV PYTHONPATH=/install/lib/python3.12/site-packages


# ==================== STAGE 2: Runtime ====================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copiar apenas as dependências instaladas do builder
COPY --from=builder /install /usr/local

# Copiar código da aplicação
COPY --from=builder /build/app ./app

# Criar usuário não-root para segurança
RUN groupadd --system appgroup && \
    useradd --system --gid appgroup --no-create-home appuser && \
    mkdir -p /data/db && \
    chown -R appuser:appgroup /app /data/db

# Rodar como usuário não-root
USER appuser

# Porta da API
EXPOSE 8000

# Comando de inicialização
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
