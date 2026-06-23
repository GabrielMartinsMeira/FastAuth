# API RESTful de Usuários — FastAPI + SQLite + JWT

API para criação, leitura, atualização e exclusão (CRUD) de usuários, com autenticação JWT (access + refresh tokens), banco de dados SQLite, rate limiting, CORS e suíte completa de testes.

## Tecnologias

| Tecnologia | Versão | Finalidade |
|---|---|---|
| Python | 3.12+ | Linguagem |
| FastAPI | 0.115+ | Framework web |
| SQLAlchemy | 2.0+ | ORM |
| SQLite | — | Banco de dados |
| python-jose | 3.4+ | Geração/validação de JWT |
| passlib + bcrypt | — | Hash de senhas |
| Pydantic | 2.0+ | Validação de dados |
| Uvicorn | 0.34+ | Servidor ASGI |
| slowapi | 0.1+ | Rate limiting (anti brute-force) |
| pytest | 9.1+ | Testes automatizados |
| httpx | 0.28+ | TestClient HTTP |
| Docker | — | Containerização |
| Docker Compose | — | Orquestração de containers |

## Estrutura do Projeto

```text
├── Dockerfile                 # Multi-stage build (builder + runtime)
├── docker-compose.yml         # Orquestração do serviço
├── .dockerignore              # Arquivos ignorados no build Docker
├── .env                       # Variáveis de ambiente (NÃO commitado)
├── .env.example               # Template para configuração do .env
├── requirements.txt           # Dependências Python
├── tests/
│   ├── conftest.py            # Fixtures compartilhadas (TestClient, banco de teste)
│   ├── test_user_service.py   # Testes unitários do UserService
│   ├── test_users_api.py      # Testes de integração /users
│   └── test_auth.py           # Testes do fluxo de autenticação
└── app/
    ├── main.py                # Entry point FastAPI (CORS + rate limiter)
    ├── config.py              # Configurações (.env + CORS + refresh token)
    ├── rate_limit.py           # Rate limiter centralizado (slowapi)
    ├── database/
    │   ├── base.py            # Base declarativa SQLAlchemy
    │   └── session.py         # Engine, sessão e dependency get_db
    ├── auth/
    │   ├── schemas.py         # TokenResponse, RefreshTokenRequest
    │   ├── security.py        # Criação/validação JWT (access + refresh)
    │   └── router.py          # POST /auth/login, POST /auth/refresh
    └── users/
        ├── models.py          # Model SQLAlchemy (data_criacao + data_atualizacao)
        ├── schemas.py         # Schemas com validação de força de senha
        ├── repository.py      # Acesso a dados (queries com paginação)
        ├── service.py         # Regras de negócio (exceções de domínio)
        ├── exceptions.py      # Exceções de domínio desacopladas do HTTP
        └── router.py          # Rotas CRUD /users (rate limited)
```

## Instalação e Execução

### Opção 1: Execução Local

#### 1. Criar ambiente virtual

```bash
python -m venv venv
```

#### 2. Ativar ambiente virtual

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

#### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

#### 4. Configurar variáveis de ambiente

Copie o template e gere uma SECRET_KEY segura:

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Edite o `.env` com a chave gerada:

```env
SECRET_KEY=cole_a_chave_gerada_aqui
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_MINUTES=1440
DATABASE_URL=sqlite:///./database.db
```

> **⚠️ IMPORTANTE:** Nunca commite o arquivo `.env` no repositório. O `.gitignore` já o exclui.

#### 5. Executar a API

```bash
python -m uvicorn app.main:app --reload
```

A API estará disponível em: **http://localhost:8000**

#### 6. Executar os testes

```bash
python -m pytest tests/ -v
```

---

### Opção 2: Execução com Docker

#### Configurar variáveis de ambiente

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# Cole a chave gerada no arquivo .env
```

> **⚠️ IMPORTANTE:** A SECRET_KEY é obrigatória. O container falhará se não estiver definida.

#### Construir e subir o container

```bash
docker-compose up --build
```

#### Subir em background

```bash
docker-compose up --build -d
```

#### Parar o container

```bash
docker-compose down
```

#### Parar e remover volumes (apaga dados do banco)

```bash
docker-compose down -v
```

> **Nota:** O Dockerfile usa **multi-stage build**. O container roda como **usuário não-root** (appuser) por segurança.

## Documentação Interativa

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Endpoints

| Método | Rota | Auth | Rate Limit | Descrição |
|---|---|---|---|---|
| `GET` | `/` | ❌ | — | Health check |
| `POST` | `/auth/login` | ❌ | 5/min | Autenticação (retorna access + refresh token) |
| `POST` | `/auth/refresh` | ❌ | 10/min | Renovar tokens com refresh token |
| `POST` | `/users` | ❌ | 3/min | Criar novo usuário (registro) |
| `GET` | `/users` | ✅ | — | Listar usuários (paginação com skip/limit) |
| `GET` | `/users/{id}` | ✅ | — | Buscar usuário por ID |
| `PUT` | `/users/{id}` | ✅ | — | Atualizar usuário |
| `DELETE` | `/users/{id}` | ✅ | — | Excluir usuário |

## Guia de Uso

### 1. Criar um usuário (registro)

A senha deve ter no mínimo 8 caracteres, com pelo menos 1 maiúscula, 1 minúscula, 1 número e 1 caractere especial.

```bash
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"nome": "João Silva", "email": "joao@email.com", "senha": "Senh@F0rte1"}'
```

### 2. Fazer login (obter tokens)

```bash
curl -X POST http://localhost:8000/auth/login \
  -d "username=joao@email.com&password=Senh@F0rte1"
```

Resposta:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### 3. Acessar rota protegida

```bash
curl -X GET "http://localhost:8000/users?skip=0&limit=10" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

### 4. Renovar tokens (refresh)

```bash
curl -X POST http://localhost:8000/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}'
```

## Segurança

| Medida | Implementação |
|---|---|
| **Hashing de senhas** | bcrypt via passlib (com salt automático) |
| **Tokens JWT** | Access token (30 min) + Refresh token (24h) com claim `type` |
| **Rate limiting** | slowapi — login 5/min, registro 3/min, refresh 10/min por IP |
| **CORS** | Middleware com origens configuráveis via `CORS_ORIGINS` |
| **Validação de senha** | Min 8 chars, maiúscula, minúscula, número, caractere especial |
| **SECRET_KEY** | Obrigatória via `.env` — sem fallback hardcoded |
| **Usuário não-root** | Container Docker roda como `appuser` (sem privilégios root) |

## Docker

### Dockerfile (Multi-stage build)

| Stage | Base | Finalidade |
|---|---|---|
| `builder` | `python:3.12-slim` | Instala dependências |
| `runtime` | `python:3.12-slim` | Copia apenas o necessário (imagem final menor) |

### Variáveis de ambiente

| Variável | Padrão | Obrigatória | Descrição |
|---|---|---|---|
| `SECRET_KEY` | — | ✅ | Chave para assinatura JWT |
| `ALGORITHM` | `HS256` | ❌ | Algoritmo de assinatura |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | ❌ | Expiração do access token (minutos) |
| `REFRESH_TOKEN_EXPIRE_MINUTES` | `1440` | ❌ | Expiração do refresh token (minutos) |
| `DATABASE_URL` | `sqlite:///./database.db` | ❌ | Caminho do banco de dados |

## Testes

A suíte contém testes organizados em 3 arquivos:

| Arquivo | Tipo | Testes | Cobertura |
|---|---|---|---|
| `test_user_service.py` | Unitário | 15 | CRUD, paginação, autenticação, exceções de domínio (mocks) |
| `test_users_api.py` | Integração | 11 | Todos os endpoints /users, status codes, validação |
| `test_auth.py` | Integração | 10 | Login, token inválido/expirado, refresh, tipo de token |

### Executar os testes

```bash
python -m pytest tests/ -v
```

### Executar com relatório de cobertura

```bash
python -m pytest tests/ -v --tb=short
```

## Arquitetura e Princípios

### Exceções de Domínio (Separation of Concerns)

O Service **não** lança `HTTPException`. Ele lança exceções de domínio puras, e o Router as traduz:

| Exceção de Domínio | HTTP Status | Módulo |
|---|---|---|
| `UserNotFoundError` | 404 Not Found | Users |
| `DuplicateEmailError` | 409 Conflict | Users |
| `InvalidCredentialsError` | 401 Unauthorized | Auth |

### Princípios Aplicados

- **SRP (Single Responsibility):** Cada módulo tem uma única responsabilidade (router → HTTP, service → negócio, repository → dados).
- **OCP (Open/Closed):** Novos recursos são adicionados em novos módulos sem alterar os existentes.
- **LSP (Liskov Substitution):** Schemas Pydantic herdam de forma consistente.
- **ISP (Interface Segregation):** Cada schema expõe apenas os campos necessários.
- **DIP (Dependency Inversion):** `UserService` recebe `UserRepository` e `CryptContext` via construtor (injeção de dependências), permitindo mocks nos testes.
- **DRY:** Componentes reutilizáveis (`get_db`, `get_current_user`, `_pwd_context`, `_validate_password_strength`).
- **KISS:** Arquitetura simples e direta, sem sobre-engenharia.
- **YAGNI:** Apenas funcionalidades solicitadas foram implementadas.
- **Separation of Concerns:** 3 camadas (Router → Service → Repository) com exceções de domínio desacopladas do HTTP.
- **Law of Demeter:** Cada camada conversa apenas com sua vizinha imediata.
- **Composition Over Inheritance:** Services e Repositories usam composição via construtor.
- **High Cohesion, Low Coupling:** Módulos `auth/` e `users/` são independentes.