# Spy Cat Agency (SCA) - Backend Service

## Project Overview

The Spy Cat Agency (SCA) is a RESTful backend service designed to manage spy cats, their missions, and mission targets. The application enables the agency to track cats, assign them to missions, and collect intelligence through target notes.

Core entities:
- **Spy Cats**: Agency operatives with attributes including name, experience, breed, and salary
- **Missions**: Assignments containing 1-3 targets, assigned to a single cat
- **Targets**: Intelligence objectives within missions, containing notes collected by cats

## Business Logic Summary

### Spy Cats
- Each cat has a unique profile with name, years of experience, breed, and salary
- Cat breed must be validated against TheCatAPI before creation
- A cat can have only one active mission at a time

### Missions
- A mission must contain a minimum of 1 and a maximum of 3 targets
- Targets are created together with the mission (single request)
- A mission cannot be deleted if it is assigned to a cat
- A mission is automatically marked as completed when all its targets are completed

### Targets and Notes
- Target notes can only be updated if the target is not marked as completed
- Target notes cannot be updated if the parent mission is completed
- Once a target is marked as completed, its notes become immutable

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend Framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy (async) |
| Migrations | Alembic |
| Validation | Pydantic |
| External API | TheCatAPI |
| Containerization | Docker + docker-compose |
| Dependency Management | Poetry |
| HTTP Client | httpx |

## Architecture Overview

The project follows a layered architecture pattern:

```
app/
├── core/
│   └── config.py                    # Settings and configuration
├── db/
│   ├── base.py                      # SQLAlchemy DeclarativeBase
│   ├── session.py                   # Async session factory
│   └── models/                      # SQLAlchemy ORM models
│       ├── spy_cat.py
│       ├── mission.py
│       └── target.py
├── exceptions.py                    # Domain exceptions
├── repositories/                    # Data access layer
│   ├── cat_repository.py
│   ├── mission_repository.py
│   └── target_repository.py
├── schemas/                         # Pydantic request/response models
│   ├── cat.py
│   ├── mission.py
│   └── target.py
├── services/                        # Business logic layer
│   ├── breed_validation_service.py  # TheCatAPI integration
│   ├── cat_service.py
│   ├── mission_service.py
│   └── target_service.py
├── routers/                         # FastAPI route handlers
│   ├── cats.py
│   ├── missions.py
│   └── targets.py
└── main.py                          # Application entry point
```

**Key architectural decisions:**
- **Routers**: HTTP layer handling requests and responses
- **Services**: Business logic and validation rules
- **Repositories**: Data access layer for database operations
- **Models**: SQLAlchemy ORM models
- **Schemas**: Pydantic models for validation and serialization

## Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# PostgreSQL Configuration
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=spy_cat_agency

# Optional
service_token=your_service_token
admin_token=your_admin_token

# Redis (optional, defaults available)
redis_host=localhost
redis_port=6379
redis_db=0
```

## Running the Project

### Using Docker

1. Clone the repository and navigate to the project directory:
```bash
git clone <repository-url>
cd CrewRedTask
```

2. Create a `.env` file with the required environment variables

3. Build and start all services:
```bash
docker-compose up --build
```

4. The API will be available at `http://localhost:8000`

5. To run only the database:
```bash
docker-compose up postgres
```

6. To stop all services:
```bash
docker-compose down
```

### Running Locally

1. Ensure Python 3.13+ and Poetry 2.0+ are installed

2. Install dependencies:
```bash
poetry install
```

3. Start PostgreSQL (via Docker or local installation):
```bash
docker-compose up postgres
```

4. Run database migrations:
```bash
poetry run alembic upgrade head
```

5. Start the development server:
```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

6. Access the API documentation:
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

## API Endpoints Overview

### Spy Cats

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/cats` | Create a new spy cat |
| `GET` | `/cats` | List all spy cats |
| `GET` | `/cats/{id}` | Get spy cat by ID |
| `PATCH` | `/cats/{id}` | Update spy cat salary |
| `DELETE` | `/cats/{id}` | Delete spy cat |

**Spy Cat Fields:**
```json
{
  "name": "string",
  "years_of_experience": "integer",
  "breed": "string (validated via TheCatAPI)",
  "salary": "number"
}
```

### Missions

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/missions` | Create mission with targets |
| `GET` | `/missions` | List all missions |
| `GET` | `/missions/{id}` | Get mission by ID |
| `DELETE` | `/missions/{id}` | Delete mission (only if not assigned) |
| `PATCH` | `/missions/{id}/assign` | Assign cat to mission |

### Targets

| Method | Endpoint | Description |
|--------|----------|-------------|
| `PATCH` | `/targets/{id}` | Update target notes and/or mark as completed |

**Target Fields:**
```json
{
  "name": "string",
  "country": "string",
  "notes": "string",
  "completed": "boolean"
}
```

**Create Mission Request Example:**
```json
{
  "targets": [
    {
      "name": "Target Alpha",
      "country": "Germany",
      "notes": ""
    },
    {
      "name": "Target Beta",
      "country": "France",
      "notes": ""
    }
  ]
}
```

## Validation & Error Handling

### Input Validation
- All request bodies are validated using Pydantic schemas
- Cat breed is validated against TheCatAPI before cat creation
- Mission must have 1-3 targets
- Target names must be unique within a mission

### Business Rule Validation

| Rule | HTTP Status | Description |
|------|-------------|-------------|
| Invalid cat breed | 400 | Breed not found in TheCatAPI |
| Cat already has active mission | 409 | Cat already assigned to an active mission |
| Mission target count invalid | 400 | Mission must have between 1 and 3 targets |
| Delete assigned mission | 409 | Cannot delete mission assigned to a cat |
| Delete cat with active mission | 409 | Cannot delete cat with an active mission |
| Update notes on completed target | 400 | Cannot update notes for completed target |
| Update notes on completed mission | 400 | Cannot update notes for completed mission |

### Exception Types

| Exception | HTTP Status | Usage |
|-----------|-------------|-------|
| `NotFoundException` | 404 | Resource not found |
| `ValidationException` | 400 | Invalid input data |
| `ConflictException` | 409 | Business rule violation |
| `ExternalServiceException` | 503 | External API unavailable |

### Standard Error Response Format
```json
{
  "detail": "Error message describing the issue"
}
```

## External Services (TheCatAPI)

The application integrates with [TheCatAPI](https://thecatapi.com/) to validate cat breeds during spy cat creation.

**Integration details:**
- Endpoint: `https://api.thecatapi.com/v1/breeds`
- Purpose: Validate that the provided breed name exists
- HTTP Client: httpx (async)

**Validation flow:**
1. User submits cat creation request with breed name
2. Service queries TheCatAPI breeds endpoint
3. If breed exists in the API response, cat is created
4. If breed does not exist, request is rejected with 400 error
5. If TheCatAPI is unavailable, request fails with 503 error

## Postman Collection

A Postman collection is available for testing all API endpoints.

**Import instructions:**
1. Open Postman
2. Click "Import" button
3. Select the `postman_collection.json` file from the repository root
4. Set the `base_url` variable to your API host (default: `http://localhost:8000`)

**Collection structure:**
- Spy Cats (CRUD operations)
- Missions (Create, List, Get, Delete, Assign)
- Targets (Update notes, Mark complete)

## Testing

The project includes a comprehensive test suite using **pytest** with **pytest-asyncio** for async test support. Tests cover all API endpoints, business rules, and edge cases.

**Key testing details:**
- External services (TheCatAPI) are mocked in tests to ensure deterministic results and avoid external dependencies
- Tests use an in-memory SQLite database for isolation and speed
- Test coverage includes: CRUD operations, validation errors, business rule enforcement, and error handling

**Run tests locally:**
```bash
# Install test dependencies
poetry install --extras test

# Run all tests
poetry run pytest

# Run tests with verbose output
poetry run pytest -v

# Run specific test file
poetry run pytest tests/test_cats.py
```

## Notes for Reviewers

1. **Async Architecture**: The application uses async SQLAlchemy with asyncpg driver for non-blocking database operations.

2. **Database Migrations**: Alembic is configured for database schema migrations.
   ```bash
   # Create a new migration
   poetry run alembic revision --autogenerate -m "description"

   # Apply migrations
   poetry run alembic upgrade head

   # Rollback migration
   poetry run alembic downgrade -1
   ```

3. **Docker Configuration**: The Dockerfile uses Poetry 2.0+ with PEP 621 pyproject.toml format. Base image is `python:3.13-slim`.

4. **Business Logic Location**: All business rules are implemented in the services layer, keeping routers focused on HTTP concerns.

5. **Dependency Injection**: Database sessions are injected via FastAPI's `Depends` mechanism using `get_postgresql_db` from `app/db/session.py`.

6. **Auto-completion Logic**: When a target is marked as completed, the service checks if all targets in the mission are completed and automatically updates the mission status.

7. **Immutability Rules**: Notes become immutable when either the target or the parent mission is marked as completed. This is enforced at the service layer before any update operation.