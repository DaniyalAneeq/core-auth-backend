# Core Auth API

Core Auth API is an asynchronous FastAPI authentication backend with user registration, login, JWT access and refresh tokens, protected user access, logout, Redis token blacklisting, PostgreSQL persistence, integration tests, and CI validation.

## Project Summary

This project is a backend-only authentication service. It provides the core pieces that most production applications need before building business features: secure password storage, token-based login, protected routes, token refresh, logout invalidation, and automated validation.

## Problem Solved

Many applications need the same authentication foundation: users must register, log in, access private endpoints, refresh expired sessions, and log out safely. This project packages those backend concerns into a clear FastAPI structure so the rest of an application can build on top of it.

## Key Features

- Async FastAPI application
- PostgreSQL-backed user storage
- SQLAlchemy 2.0 async database access
- Password hashing with Passlib and bcrypt
- JWT access and refresh tokens with `python-jose`
- Bearer authentication for protected routes
- Redis-backed access token blacklist for logout
- Protected `GET /users/me` route
- Async integration tests with HTTPX
- Ruff linting, Bandit security scanning, and pytest in GitHub Actions CI

## Architecture Overview

The application is split by responsibility:

- `app/core`: configuration, security helpers, and Redis utilities
- `app/db`: SQLAlchemy base class, async engine, and session dependency
- `app/models`: database models
- `app/schemas`: Pydantic request and response models
- `app/auth`: registration, login, refresh, logout, JWT logic, and auth dependencies
- `app/users`: protected user routes
- `tests`: async integration tests for the authentication lifecycle

FastAPI receives requests, validates input with Pydantic schemas, uses SQLAlchemy async sessions for PostgreSQL queries, hashes passwords before storage, issues JWTs for authentication, and uses Redis to block logged-out access tokens.

## Tech Stack

- FastAPI: Python web framework for building APIs quickly with automatic validation and OpenAPI docs.
- PostgreSQL: Relational database used to persist users.
- Redis: In-memory data store used here for token blacklisting.
- SQLAlchemy: Python database toolkit and ORM.
- asyncpg: Async PostgreSQL driver used by SQLAlchemy.
- Pydantic Settings: Environment-based project configuration.
- Passlib + bcrypt: Password hashing tools.
- python-jose: JWT encoding and decoding.
- HTTPX: Async test client.
- pytest + pytest-asyncio: Test framework for async tests.
- Ruff: Fast Python linter.
- Bandit: Python security scanner.
- GitHub Actions: CI pipeline that runs lint, security checks, and tests automatically.

## Authentication Flow

1. A user registers with an email and password.
2. The password is hashed before it is saved. The plaintext password is never stored.
3. The user logs in with email and password.
4. The API verifies the password hash.
5. The API returns an access token and a refresh token.
6. The client sends the access token in the `Authorization` header to access protected routes.
7. When the access token expires, the client can use the refresh token to request a new token pair.
8. On logout, the current access token is added to Redis so it cannot be reused.

## Token Lifecycle

JWT means JSON Web Token. It is a signed string that carries claims such as the user id, token type, issue time, expiry time, and unique token id.

An access token is short-lived and used to access protected routes. It is sent like this:

```text
Authorization: Bearer <access_token>
```

A refresh token lasts longer and is used only to get a new access token and refresh token. This keeps normal API requests short-lived while still allowing the user to stay signed in.

Bearer authentication means the API trusts the holder of a valid token. Because of that, tokens must be protected by the client and sent only over HTTPS in real deployments.

## Redis Blacklist

JWTs are normally stateless: once issued, they remain valid until they expire. Logout needs a way to reject a token before expiry.

This project stores the logged-out access token `jti` in Redis using this key format:

```text
token_blacklist:{jti}
```

The Redis key expires when the token would naturally expire. Protected routes check Redis before returning the current user. If the token is blacklisted, the request returns `401`.

## Project Structure

```text
core-auth/
├── app/
│   ├── auth/
│   │   ├── deps.py
│   │   ├── jwt.py
│   │   └── router.py
│   ├── core/
│   │   ├── config.py
│   │   ├── redis.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   │   └── user.py
│   ├── schemas/
│   │   ├── auth.py
│   │   └── user.py
│   ├── users/
│   │   └── router.py
│   └── main.py
├── tests/
│   ├── conftest.py
│   └── test_auth_flow.py
├── .github/workflows/ci.yml
├── .env.example
├── pytest.ini
├── requirements.txt
└── pyproject.toml
```

## Environment Variables

Create a local `.env` from `.env.example` and adjust secrets before real use.

```env
PROJECT_NAME=Core Auth API
PROJECT_VERSION=1.0.0
PROJECT_DESCRIPTION=Advanced asynchronous authentication backend system
ENVIRONMENT=development

DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:5433/core_auth
REDIS_URL=redis://127.0.0.1:6379/0

ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

ACCESS_TOKEN_SECRET_KEY=change-me-access-secret
REFRESH_TOKEN_SECRET_KEY=change-me-refresh-secret
JWT_ALGORITHM=HS256
```

Local Docker maps PostgreSQL to port `5433` to avoid conflicts with an existing local PostgreSQL installation. GitHub Actions CI uses port `5432` because service containers run in a clean Linux environment.

## Local Setup

Install dependencies with uv:

```bash
uv sync --all-extras --dev
uv pip install -r requirements.txt
```

Copy the example environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

## Running PostgreSQL and Redis Locally

This project intentionally provides Docker commands for dependencies only. It does not include a Dockerfile or docker-compose.yml.

PostgreSQL:

```bash
docker run --name core-auth-postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=core_auth \
  -p 5433:5432 \
  -d postgres:16
```

Redis:

```bash
docker run --name core-auth-redis -p 6379:6379 -d redis:7
```

## Running the FastAPI Server

```bash
uv run fastapi dev app/main.py
```

The app creates local database tables on startup using SQLAlchemy metadata. This is useful for this learning project. Production projects normally use migrations such as Alembic.

## API Documentation

When the server is running:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## API Endpoints

| Method | Path | Purpose | Auth Required |
| --- | --- | --- | --- |
| GET | `/` | Health-style root message | No |
| GET | `/health` | Basic health check | No |
| POST | `/auth/register` | Register a user | No |
| POST | `/auth/login` | Log in and receive tokens | No |
| POST | `/auth/refresh` | Exchange refresh token for new tokens | No |
| POST | `/auth/logout` | Blacklist current access token | Yes |
| GET | `/users/me` | Return current active user | Yes |

## Running Tests

The integration tests require PostgreSQL and Redis to be running and reachable through the configured environment variables.

```bash
uv run pytest -v
```

The tests cover registration, duplicate registration, login, protected route access, refresh, wrong token type handling, logout, blacklisted token rejection, and wrong password login.

## Running Lint and Security Checks

```bash
uv run ruff check app tests
uv run bandit -r app
uv run pytest -v
uv run fastapi dev app/main.py
```

## GitHub Actions CI

The CI pipeline is defined in `.github/workflows/ci.yml`.

It runs on pushes and pull requests for `main` and `dev`. The workflow starts PostgreSQL 16 and Redis 7 service containers, installs Python 3.12 and uv, installs dependencies, then runs:

```bash
uv run ruff check app tests
uv run bandit -r app
uv run pytest -v
```

CI uses:

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/core_auth_test
REDIS_URL=redis://127.0.0.1:6379/0
ENVIRONMENT=test
```

## Security Notes

- Passwords are hashed with bcrypt before storage.
- Plaintext passwords are never returned by API responses.
- JWT secrets in `.env.example` are placeholders and must be replaced.
- Access tokens are short-lived.
- Refresh tokens are separated from access tokens and signed with a different secret.
- Logout blacklists the current access token in Redis until it expires.
- Protected routes use Bearer authentication.
- Run the Bandit security scan before merging changes.

## What Is Intentionally Not Included

- Dockerfile
- docker-compose.yml
- Deployment configuration
- Alembic migrations
- Email verification
- Password reset
- Role/permission system beyond `is_superuser`
- Rate limiting
- Refresh token blacklist or rotation persistence
- Production secret management

## Final Validation Checklist

Before considering the project ready for review:

- PostgreSQL is running locally on port `5433`.
- Redis is running locally on port `6379`.
- `.env` exists and matches local ports.
- `uv run ruff check app tests` passes.
- `uv run bandit -r app` passes.
- `uv run pytest -v` passes.
- `uv run fastapi dev app/main.py` starts the API.
- Swagger UI opens at `http://127.0.0.1:8000/docs`.
