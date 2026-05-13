# Contributing to Notas al Margen Backend

Thank you for contributing to Notas al Margen. This guide explains how to work with the project.

## Local Setup

### Prerequisites

- Python 3.11 or 3.12
- Git

### Setup

```bash
# Clone the repo
git clone <repo-url>
cd notas-al-margen-backend

# Windows
./dev.bat

# macOS/Linux
./dev.sh
```

This creates `.venv/`, installs dependencies, and starts the server at `http://localhost:8000`.

## Workflow

### 1. Create a branch

```bash
# From develop (main development branch)
git checkout develop
git pull origin develop

# Create a descriptive branch
git checkout -b feature/auth-register      # new feature
git checkout -b bugfix/annotation-save     # bug fix
git checkout -b chore/update-deps          # maintenance
```

### 2. Work locally

```bash
# Make changes, commit frequently
git add .
git commit -m "feat: implement JWT validation in auth middleware"
```

### 3. Tests and quality

Before pushing:

```bash
# Unit tests
pytest

# With coverage
pytest --cov=. --cov-report=term-missing

# Type checking (optional)
mypy app --ignore-missing-imports
```

If there are errors, fix them. **Do not push without pytest passing.**

### 4. Push and pull request

```bash
git push origin feature/auth-register
```

Go to GitHub → **New Pull Request** → Complete the template (appears automatically).

### 5. Review and merge

- Wait for maintainer approval
- Resolve conflicts if applicable
- Merge to `develop` (NOT directly to `main`)

## Code Conventions

### Commits

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add JWT token refresh endpoint
fix: handle empty user_id in annotations API
docs: update README with testing section
chore: upgrade fastapi to 0.137.0
ci: add mypy to workflow
```

**Format:**

```
<type>(<scope>): <subject>
<blank line>
<body>
```

**Types:**

- `feat`: New functionality
- `fix`: Bug fix
- `docs`: Documentation changes
- `chore`: Dependency or config updates
- `ci`: CI/CD workflow changes
- `refactor`: Restructure without changing functionality
- `test`: Add or modify tests

### Code

- **Style**: PEP 8 (use editor with formatter or `black`)
- **Type hints**: Always use type hints in public functions
- **Async**: Use `async def` for endpoints (FastAPI supports it)
- **Error handling**: Raise specific exceptions, not generic ones

Example:

```python
from fastapi import HTTPException, status
from pydantic import BaseModel, EmailStr

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str

async def register(data: UserRegisterRequest) -> dict:
    """Register a new user."""
    if not data.password or len(data.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 chars"
        )
    # ... rest of logic
    return {"user_id": 123, "token": "jwt..."}
```

### Tests

- **File**: `tests/test_<feature>.py`
- **Naming**: `def test_<feature>_<scenario>():`
- **Coverage**: Minimum 70% for new features
- **Async**: Use `pytest-asyncio`

Example:

```python
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_register_valid_user():
    """User registration with valid email and password succeeds."""
    response = client.post("/auth/register", json={
        "email": "test@example.com",
        "password": "secure123"
    })
    assert response.status_code == 201
    assert "token" in response.json()

def test_register_short_password():
    """Registration fails with password < 8 chars."""
    response = client.post("/auth/register", json={
        "email": "test@example.com",
        "password": "short"
    })
    assert response.status_code == 400
```

## Branch Strategy

| Branch      | Purpose                | Triggered CI      |
| ----------- | ---------------------- | ----------------- |
| `main`      | Production (releases)  | ✅ Tests + deploy |
| `develop`   | Integration (default)  | ✅ Tests          |
| `staging`   | Pre-prod (final check) | ✅ Tests          |
| `feature/*` | Work in progress       | ❌ No auto CI     |

**Flow:**

```
feature/xyz → PR to develop → (review) → merge develop
develop → (when stable) → PR to staging → (final check) → merge staging
staging → (ready to ship) → PR to main → (release) → merge main
```

## Issues and PRs

### Creating an issue

- Use the appropriate template (bug, feature, chore)
- Be specific: what, why, how to reproduce
- Include steps, context, logs if applicable
- Tag with related epic

### Creating a PR

- Use the PR template (appears automatically)
- Compare against the correct branch (usually `develop`)
- Link to issues: "Closes #123"
- Write clear description and acceptance criteria

## CI/CD

The GitHub Actions workflow runs on:

- Push to `main`, `develop`, `staging`
- PRs to those branches

Executes:

1. Tests (pytest) on Python 3.11 and 3.12
2. Coverage reporting (codecov)
3. Optional type checking (mypy)

**If something fails:**

- Go to GitHub Actions tab
- Check logs of the failed job
- Fix locally and push again

## Reporting bugs

If you find a bug:

1. Open an issue with "Bug report" template
2. Describe:
   - What you expected
   - What happened
   - Steps to reproduce
   - Logs/errors

Someone will triage it and assign priority.

## Questions?

- **Technical**: Open a Discussion
- **Bugs**: Open an Issue
- **Features**: Discuss in a Discussion first

---

**Thank you for maintaining Notas al Margen! 🎉**
