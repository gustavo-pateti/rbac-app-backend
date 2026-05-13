# Notas al Margen — Backend

FastAPI backend for Notas al Margen MVP — a collaborative reading platform with annotations, comments, and book clubs.

**Status**: MVP with authentication, RBAC, and user management fully implemented. Real-time features (WebSockets, live comments) coming in future releases.

## Table of Contents

- [Stack](#stack)
- [Quick Start](#quick-start)
- [Environment Configuration](#environment-configuration)
- [Database Setup](#database-setup)
- [Architecture & Design](#architecture--design)
- [API Documentation](#api-documentation)
- [Development](#development)
  - [Testing Strategy](#testing-strategy)
  - [Code Quality Tools](#code-quality-tools)
  - [Continuous Integration (CI/CD)](#continuous-integration-cicd)
  - [Database Migrations](#database-migrations)
  - [Scripts & Utilities](#scripts--utilities)
- [Quick Reference](#quick-reference)
- [Status & Roadmap](#status--roadmap)
- [Contributing](#contributing)

## Stack

| Component            | Technology                                | Version          | Status         |
| -------------------- | ----------------------------------------- | ---------------- | -------------- |
| **Framework**        | FastAPI + Pydantic                        | 0.136.1 / 2.13.4 | ✅ Implemented |
| **Database**         | PostgreSQL + SQLAlchemy                   | 2.0.49           | ✅ Implemented |
| **Async Driver**     | asyncpg                                   | 0.31.0           | ✅ Implemented |
| **Migrations**       | Alembic                                   | 1.18.4           | ✅ Implemented |
| **Authentication**   | JWT (python-jose)                         | 3.5.0            | ✅ Implemented |
| **Password Hashing** | Argon2 (argon2-cffi)                      | 25.1.0           | ✅ Implemented |
| **Authorization**    | RBAC with 3 roles (Reader, Writer, Admin) | Custom           | ✅ Implemented |
| **Real-time**        | WebSockets                                | N/A              | 🔄 Planned     |
| **Testing**          | pytest + pytest-asyncio                   | 9.0.3 / 1.3.0    | ✅ Implemented |
| **Code Quality**     | Ruff + MyPy                               | 0.15.12 / 2.0.0  | ✅ Implemented |

## Quick Start

### Prerequisites

- **Python**: 3.11 or 3.12
- **PostgreSQL**: 12 or higher (local or remote)
- **pip**: Python package manager (comes with Python)

### Local Development

#### 1. Start the Development Server

**Windows:**

```bash
dev.bat
```

**macOS / Linux:**

```bash
./dev.sh
```

This script automatically:

1. Creates a Python virtual environment (`.venv`)
2. Installs all dependencies from `requirements-dev.txt`
3. Starts the FastAPI development server

#### 2. Access the API

- **API Base**: `http://localhost:8000`
- **Swagger UI (Interactive Docs)**: `http://localhost:8000/docs`
- **ReDoc (Alternative Docs)**: `http://localhost:8000/redoc`
- **Health Check**: `GET http://localhost:8000/health`

### Important: Configure Database First

Before running the server for the first time, you must set up the database. See [Database Setup](#database-setup) section.

## Environment Configuration

Create a `.env` file in the project root. Use `.env.example` as a template:

```bash
cp .env.example .env
```

**Required Environment Variables:**

| Variable                      | Default          | Required | Description                                                                                                                                               |
| ----------------------------- | ---------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL`                | N/A              | **Yes**  | PostgreSQL connection string: `postgresql://user:password@localhost:5432/notas_al_margen`                                                                 |
| `SECRET_KEY`                  | N/A              | **Yes**  | Secret key for JWT signing. Use a strong random string (min 32 characters). Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `ALGORITHM`                   | `HS256`          | No       | JWT algorithm (do not change unless you know what you're doing)                                                                                           |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `11520` (8 days) | No       | JWT token expiration time in minutes                                                                                                                      |

**Example `.env`:**

```
DATABASE_URL=postgresql://admin:mypassword@localhost:5432/notas_al_margen
SECRET_KEY=your-super-secret-key-at-least-32-characters-long
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=11520
```

**Important Security Notes:**

- **Never commit `.env` to version control** — it's already in `.gitignore`
- Generate a strong `SECRET_KEY` for production
- Use environment-specific secrets for dev, staging, and production

## Database Setup

### 1. Create PostgreSQL Database

Ensure PostgreSQL is running, then create the database:

```bash
# Using psql (PostgreSQL command-line tool)
psql -U postgres
CREATE DATABASE notas_al_margen;
\q
```

Or update your `.env` with a different database name and connection string.

### 2. Run Database Migrations

Alembic manages schema changes. Run pending migrations:

```bash
# Activate virtual environment first
.venv\Scripts\activate       # Windows
source .venv/bin/activate   # macOS/Linux

# Run migrations
alembic upgrade head
```

**What this does:**

- Applies all pending migrations from `alembic/versions/`
- Updates the `_prisma_migrations` table to track applied migrations
- Creates database tables: `users`, `roles`, `user_roles`

### 3. Seed Initial Roles

The application requires three predefined roles. Run the seed script:

```bash
python scripts/seed_roles.py
```

**Roles created:**

- **Reader**: Can read books and create comments
- **Writer**: Can read books, create/edit chapters, and create comments
- **Admin**: Has all permissions (wildcard `*`)

**Note:** New users are automatically assigned the `Reader` role on registration.

### 4. Verify Database Setup

```bash
# Check migrations status
alembic current

# Connect and verify tables exist
psql -U admin -d notas_al_margen -c "\dt"
```

## Architecture & Design

### Modular Structure

The application follows a clean, scalable architecture:

```
app/
├── main.py              # FastAPI application factory
├── core/                # Core infrastructure
│   ├── config.py        # Settings and environment variables (Pydantic)
│   ├── database.py      # SQLAlchemy engine, session factory, Base class
│   ├── security.py      # Password hashing and JWT utilities
│   └── permissions.py   # RBAC role-to-permission mapping
├── features/            # Feature modules (vertical slicing)
│   ├── auth/            # Authentication routes and logic
│   │   ├── router.py    # Login/register endpoints
│   │   ├── schemas.py   # Pydantic request/response models
│   │   ├── service.py   # JWT and permission helpers
│   │   └── dependencies.py  # Permission checkers
│   └── users/           # User management
│       ├── models.py    # SQLAlchemy User and Role models
│       └── service.py   # User CRUD and authentication logic
└── shared/              # Cross-cutting concerns
    └── exceptions.py    # Global exception handlers

tests/                   # Unit and integration tests
scripts/                 # Utility scripts (seed_roles.py)
alembic/                 # Database migrations
```

### Key Design Patterns

#### 1. **Async-First with SQLAlchemy**

- All database operations are async using `sqlalchemy[asyncio]` and `asyncpg`
- Enables high-concurrency request handling without blocking I/O

#### 2. **Role-Based Access Control (RBAC)**

- Three predefined roles with granular permissions
- `PermissionChecker` dependency validates permissions on protected endpoints
- Example:
  ```python
  @router.post("/create-chapter")
  async def create_chapter(user: User = Depends(PermissionChecker("chapter:create"))):
      # Only users with chapter:create permission can access this
  ```

#### 3. **JWT Authentication Flow**

1. User registers → password hashed with Argon2 → stored in DB
2. User logs in → credentials verified → JWT token generated with roles embedded
3. Protected endpoints → token decoded → user roles extracted → permissions checked

#### 4. **Dependency Injection (FastAPI)**

- `get_db()` — provides AsyncSession for database access
- `oauth2_scheme` — extracts JWT from Authorization header
- `get_current_user()` — validates token and returns User object
- `PermissionChecker()` — validates permissions before endpoint execution

#### 5. **Pydantic for Validation & Settings**

- Request/response schemas with automatic validation
- Settings from `.env` with type safety
- Field validation (email format, password length, etc.)

### Database Schema

**Current Tables:**

```sql
-- Roles (predefined: Reader, Writer, Admin)
CREATE TABLE roles (
    id INTEGER PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    description VARCHAR(255)
);

-- Users with timestamps
CREATE TABLE users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Role assignments (many-to-many)
CREATE TABLE user_roles (
    user_id BIGINT FOREIGN KEY REFERENCES users(id),
    role_id INTEGER FOREIGN KEY REFERENCES roles(id),
    PRIMARY KEY (user_id, role_id)
);
```

## API Documentation

### Authentication Endpoints

All endpoints are documented interactively in **Swagger UI** at `http://localhost:8000/docs`

#### User Registration

- **Endpoint**: `POST /api/v1/auth/register`
- **Request Body**:
  ```json
  {
    "email": "user@example.com",
    "password": "securepassword123"
  }
  ```
- **Success Response** (201 Created):
  ```json
  {
    "id": 1,
    "email": "user@example.com",
    "is_active": true,
    "roles": ["Reader"],
    "permissions": ["book:read", "comment:create"]
  }
  ```
- **Error Responses**:
  - 400: Email already registered
  - 422: Invalid email format or password < 8 characters

#### User Login

- **Endpoint**: `POST /api/v1/auth/login`
- **Request Body** (OAuth2 form):
  ```json
  {
    "username": "user@example.com",
    "password": "securepassword123"
  }
  ```
- **Success Response** (200 OK):
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "roles": ["Reader"],
    "permissions": ["book:read", "comment:create"]
  }
  ```
- **Error Responses**:
  - 401: Incorrect email or password

#### Get Current User Profile

- **Endpoint**: `GET /api/v1/auth/me`
- **Authentication**: Required (Bearer token)
- **Request Headers**:
  ```
  Authorization: Bearer <access_token>
  ```
- **Success Response** (200 OK):
  ```json
  {
    "id": 1,
    "email": "user@example.com",
    "is_active": true,
    "roles": ["Reader"],
    "permissions": ["book:read", "comment:create"]
  }
  ```
- **Error Responses**:
  - 401: Missing or invalid token

#### Health Check

- **Endpoint**: `GET /health`
- **Success Response**:
  ```json
  {
    "status": "available",
    "version": "1.0.0"
  }
  ```

### Using Authenticated Endpoints

Include the JWT token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

**In Swagger UI:**

1. Click the "Authorize" button at the top
2. Paste your token in the `Bearer <token>` format
3. Subsequent requests will include the token automatically

### Error Handling

All errors follow a consistent JSON format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

**Common HTTP Status Codes:**

- `200 OK` — Request succeeded
- `201 Created` — Resource created
- `400 Bad Request` — Invalid input (duplicate email, weak password, etc.)
- `401 Unauthorized` — Missing or invalid token
- `403 Forbidden` — Insufficient permissions
- `422 Unprocessable Entity` — Validation error (see details)
- `500 Internal Server Error` — Server error

## Development

### Testing Strategy

#### Test Structure

Tests are organized by feature and layer:

```
tests/
├── conftest.py              # Shared fixtures and test configuration
├── core/
│   └── test_security.py     # Security utilities (password hashing, JWT)
└── features/
    ├── auth/
    │   └── test_router.py   # Authentication endpoints
    └── users/
        ├── test_service.py  # User service logic
        └── test_models.py   # Database model constraints
```

#### Shared Fixtures (conftest.py)

The `conftest.py` file provides three key fixtures:

1. **`setup_db`** (autouse) — Drops and recreates tables before each test for complete isolation
2. **`db_session`** — Async database session for direct model testing
3. **`client`** — AsyncClient with FastAPI app and dependency injection override

```python
# Example: Using fixtures in a test
async def test_my_feature(client: AsyncClient, db_session: AsyncSession):
    # client: HTTP client to make requests to endpoints
    response = await client.post("/api/v1/auth/login", json={...})

    # db_session: Direct database access for setup or assertions
    user = await UserService.get_by_email(db_session, email="test@example.com")
```

#### Asynchronous Testing with pytest-asyncio

All tests are **async** and use `pytest-asyncio` for async/await support:

```python
# Tests use async def and await
async def test_register_success(client):
    response = await client.post(f"{API_PREFIX}/auth/register", json=payload)
    assert response.status_code == 201
```

#### Test Isolation & Database

- **Test Database**: Uses `TEST_DATABASE_URL` (appends `_test` to DATABASE_URL)
- **NullPool**: Prevents connection reuse and race conditions
- **Per-Test Setup**: Tables dropped/created before each test ensures no data leakage
- **Automatic Rollback**: Sessions rollback after each test

#### Running Tests

```bash
# Activate virtual environment first
.venv\Scripts\activate       # Windows
source .venv/bin/activate   # macOS/Linux

# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/features/auth/test_router.py -v

# Run specific test function
pytest tests/features/auth/test_router.py::test_register_success -v

# Run all tests in a feature (e.g., auth)
pytest tests/features/auth/ -v

# Run all tests in core module
pytest tests/core/ -v

# Run with verbose output showing all test names
pytest -v

# Run tests and show print statements
pytest -s
```

#### Coverage Reports

```bash
# Show missing lines in coverage
pytest --cov=app --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=app --cov-report=html
# Open htmlcov/index.html in browser

# Coverage with specific file
pytest --cov=app/core --cov-report=term-missing
```

#### Testing Patterns

**Testing Endpoint Logic:**

```python
# Use client fixture to test endpoints
async def test_login_success(client, db_session):
    # Setup: Create a user
    db_session.add(Role(name="Reader"))
    await db_session.commit()

    # Execute: Make request
    response = await client.post(f"{API_PREFIX}/auth/login",
                                json={"username": "user@test.com", "password": "pass123"})

    # Assert: Check response
    assert response.status_code == 200
    assert "access_token" in response.json()
```

**Testing Service Logic:**

```python
# Use db_session fixture for direct service testing
async def test_create_user_logic(db_session):
    # Setup database state
    db_session.add(Role(name="Reader"))
    await db_session.commit()

    # Call service
    user = await UserService.create(db_session, email="test@test.com", password="pwd123")

    # Assert results
    assert user.email == "test@test.com"
    assert user.hashed_password != "pwd123"  # Verify it's hashed
    assert user.roles[0].name == "Reader"
```

**Testing Model Constraints:**

```python
# Test database constraints at the model level
async def test_unique_email_constraint(db_session):
    email = "duplicate@test.com"
    user1 = User(email=email, hashed_password="hash")
    db_session.add(user1)
    await db_session.commit()

    user2 = User(email=email, hashed_password="hash2")
    db_session.add(user2)

    with pytest.raises(IntegrityError):
        await db_session.commit()
```

**Testing Security Functions:**

```python
# Test utilities in isolation
def test_password_hashing():
    pwd = "secure_password"
    hashed = get_password_hash(pwd)

    assert hashed != pwd  # Password is transformed
    assert verify_password(pwd, hashed) is True  # Can verify correct password
    assert verify_password("wrong", hashed) is False  # Rejects incorrect password
```

### Code Quality Tools

**Linting (Ruff):**

```bash
# Check code style
ruff check app/

# Automatically fix fixable issues
ruff check app/ --fix
```

**Type Checking (MyPy):**

```bash
# Check for type errors
mypy app/ --ignore-missing-imports
```

**Combined Quality Check:**

```bash
# Run all quality checks in one command
pytest --cov=app && ruff check app/ && mypy app/ --ignore-missing-imports
```

### Continuous Integration (CI/CD)

**GitHub Actions Workflow**: `.github/workflows/backend-tests.yml`

The CI/CD pipeline automatically runs tests on:

- **Triggers**: Push to `main`, `staging`, `develop` branches; Pull Requests to these branches
- **Python Versions**: 3.11 and 3.12 (matrix testing)
- **Database**: PostgreSQL 16 service container for integration tests
- **Steps**:
  1. Checkout code
  2. Set up Python environment
  3. Cache pip dependencies
  4. Install requirements
  5. Run pytest with coverage report
  6. Upload coverage to Codecov
  7. Run MyPy type checking

**Environment Variables in CI:**

- `DATABASE_URL`: PostgreSQL connection string to test database
- `SECRET_KEY`: Test placeholder (overrides local .env)

**Coverage Reporting:**

- Test results and coverage metrics uploaded to Codecov
- Badge available for inclusion in documentation

**Skipping CI for Certain Commits:**
Add `[skip ci]` to your commit message to skip the workflow (use sparingly for documentation-only changes).

### Database Migrations

**Check current migration status:**

```bash
alembic current
```

**Create a new migration** (after modifying models):

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add new_column to users table"

# Review the generated migration file in alembic/versions/
# Then apply it:
alembic upgrade head
```

**Rollback to previous migration:**

```bash
alembic downgrade -1
```

### Scripts & Utilities

#### Seed Database Roles (scripts/seed_roles.py)

Initialize the database with default system roles. This script is **idempotent** — it can be run multiple times without creating duplicates.

**Run the seed script:**

```bash
# Activate virtual environment first
.venv\Scripts\activate       # Windows
source .venv/bin/activate   # macOS/Linux

# Run seed_roles.py
python scripts/seed_roles.py
```

**What it does:**

- Creates three system roles in the database: **Reader**, **Writer**, **Admin**
- Checks if each role already exists (idempotent — safe to run multiple times)
- Prints status of each role (created or already exists)
- These roles are required before users can register

**Role Definitions:**

- **Reader**: Standard user with read-only access to features (`book:read`, `comment:create`)
- **Writer**: Creator role allowed to publish content (`book:create`, `chapter:create`, `chapter:edit`, `comment:create`)
- **Admin**: Superuser with full permissions (`*` wildcard)

**When to run:**

- After first database setup (after migrations)
- On production deployment (idempotent, won't cause errors)
- Never needs to run again for development unless you delete roles manually

### Pre-commit Setup (Optional)

To automatically run linting and type checking before commits:

```bash
# Install pre-commit hook
pre-commit install

# Test the hook manually
pre-commit run --all-files
```

This requires adding a `.pre-commit-config.yaml` file to the project (to be implemented).

## Quick Reference

### Common Development Commands

| Task                            | Command                                                                                 |
| ------------------------------- | --------------------------------------------------------------------------------------- |
| **Start dev server**            | `dev.bat` (Windows) or `./dev.sh` (macOS/Linux)                                         |
| **Activate venv**               | `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (macOS/Linux)         |
| **Install dependencies**        | `pip install -r requirements-dev.txt`                                                   |
| **Run all tests**               | `pytest`                                                                                |
| **Run tests with coverage**     | `pytest --cov=app --cov-report=term-missing`                                            |
| **Run specific test file**      | `pytest tests/features/auth/test_router.py -v`                                          |
| **Run specific feature tests**  | `pytest tests/features/auth/ -v`                                                        |
| **Run specific test function**  | `pytest tests/features/auth/test_router.py::test_register_success -v`                   |
| **Run tests with print output** | `pytest -s`                                                                             |
| **Check code style**            | `ruff check app/`                                                                       |
| **Fix linting issues**          | `ruff check app/ --fix`                                                                 |
| **Type check**                  | `mypy app/ --ignore-missing-imports`                                                    |
| **Run all CI checks locally**   | `pytest --cov=app && ruff check app/ && mypy app/ --ignore-missing-imports`             |
| **Run migrations**              | `alembic upgrade head`                                                                  |
| **Seed database roles**         | `python scripts/seed_roles.py`                                                          |
| **Check migration status**      | `alembic current`                                                                       |
| **Create new migration**        | `alembic revision --autogenerate -m "description"`                                      |
| **View API docs (Swagger UI)**  | Open `http://localhost:8000/docs`                                                       |
| **Reset dev environment**       | `rm -rf .venv` (macOS/Linux) or `rmdir /s .venv` (Windows), then run `dev.bat`/`dev.sh` |

### Environment Variable Quick Reference

```bash
# Generate a strong SECRET_KEY
python -c "import secrets; print(secrets.token_urlsafe(32))"

# PostgreSQL connection string format
postgresql://[user]:[password]@[host]:[port]/[database]

# Example local setup
postgresql://admin:mypassword@localhost:5432/notas_al_margen

# Example test database (automatically appended with _test)
# If DATABASE_URL=postgresql://...@localhost:5432/notas_al_margen
# Test DB will be: postgresql://...@localhost:5432/notas_al_margen_test
```

## Status & Roadmap

### ✅ Implemented (MVP)

- [x] **Authentication System**
  - User registration with email validation
  - User login with JWT token generation
  - Password hashing with Argon2
  - JWT token validation and refresh logic

- [x] **Role-Based Access Control (RBAC)**
  - Three predefined roles: Reader, Writer, Admin
  - Granular permission mapping (e.g., `book:read`, `chapter:create`)
  - Flexible `PermissionChecker` dependency for route protection
  - Automatic role assignment on user registration (default: Reader)

- [x] **User Management**
  - User registration and profile
  - Role assignment and management
  - User activation/deactivation
  - Timestamp tracking (created_at, updated_at)

- [x] **Database Infrastructure**
  - Async PostgreSQL with SQLAlchemy ORM
  - Alembic migrations for schema versioning
  - Database seeding scripts (seed_roles.py)
  - Timestamp mixin for audit trails

- [x] **API Structure**
  - RESTful endpoints following OpenAPI/Swagger spec
  - CORS configuration for frontend communication
  - Global exception handling
  - Health check endpoint

- [x] **Testing & Quality**
  - pytest with async support
  - Type checking with MyPy
  - Linting with Ruff
  - CI/CD pipeline with GitHub Actions

### 🔄 In Development

- [ ] **User Profile Endpoints**
  - GET `/api/v1/users/me` — current user profile
  - PATCH `/api/v1/users/me` — update profile
  - DELETE `/api/v1/users/me` — account deletion

### 🔜 Planned

- [ ] **Books & Annotations**
  - Upload and manage books
  - Create and retrieve annotations
  - Comment on annotations
  - Permission-based access to books

- [ ] **Real-time Collaboration (WebSockets)**
  - Live comment threads
  - User presence in books
  - Real-time annotation updates

- [ ] **Advanced RBAC**
  - Custom role creation
  - Permission delegation
  - Audit logging for permission changes

- [ ] **Performance & Monitoring**
  - Query optimization and caching
  - Logging with structured logs
  - APM/monitoring integration
  - Rate limiting

- [ ] **Deployment**
  - Production-ready environment configuration
  - Database backup and recovery strategy
  - API versioning strategy
  - API documentation deployment

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for:

- Branch strategy (develop, main, feature branches)
- Commit message conventions (Conventional Commits)
- Pull request workflow
- Code quality standards

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Async Guide](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Migrations](https://alembic.sqlalchemy.org/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8725)
- [OAuth2 Password Flow](https://fastapi.tiangolo.com/advanced/security/oauth2-scopes/)
- [Pydantic Validation](https://docs.pydantic.dev/latest/)

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [AsyncIO Guide](https://docs.python.org/3/library/asyncio.html)

## License

Part of the Notas al Margen project.
