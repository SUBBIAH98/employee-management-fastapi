# Employee Management API

A FastAPI application for registering accounts and managing employee records. The API uses SQLAlchemy for persistence, Pydantic for request and response validation, and JWT bearer tokens to protect employee endpoints.

## Features

- Account registration and login
- JWT-protected employee CRUD endpoints
- Employee search, department and active-status filters, and pagination
- PostgreSQL for local development
- SQLite-backed tests
- Interactive API documentation at `/docs`

## Requirements

- Python 3.10 or later
- Docker Desktop (for the PostgreSQL development database)

## Local setup

Run these commands from the project directory in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root with your local settings:

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/employee_db
JWT_SECRET_KEY=<a-long-random-secret>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Use the PostgreSQL user and password configured for your local database. To start the database service defined in `compose.yaml`:

```powershell
docker compose up -d db
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs` for the interactive Swagger UI.

## Configuration

Settings are loaded from environment variables and `.env` by `app.config.Settings`.

| Variable | Required | Default |
| --- | --- | --- |
| `DATABASE_URL` | Yes | — |
| `JWT_SECRET_KEY` | Yes | — |
| `JWT_ALGORITHM` | No | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` |

Keep `.env` local and use a unique, strong JWT secret outside development. The values in `tests/conftest.py` are test-only settings.

## API overview

### Authentication

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/auth/register` | Register with an email and password |
| `POST` | `/auth/login` | Exchange form-encoded credentials for a bearer token |

Registration accepts JSON:

```json
{
  "email": "admin@example.com",
  "password": "strong-password"
}
```

Login uses OAuth2 form fields: `username` (the email) and `password`. Use the returned `access_token` in the `Authorization: Bearer <token>` header for employee endpoints.

### Employees

All employee endpoints require authentication.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/employees` | Create an employee |
| `GET` | `/employees` | List employees with optional filters and pagination |
| `GET` | `/employees/{employee_id}` | Get one employee |
| `PUT` | `/employees/{employee_id}` | Replace an employee's editable fields |
| `DELETE` | `/employees/{employee_id}` | Delete an employee |

An employee record has `full_name`, `email`, `department`, `role_title`, `salary`, and `is_active` fields. The create and update requests validate these fields; the update request expects the full set of editable fields.

`GET /employees` accepts:

| Query parameter | Behavior |
| --- | --- |
| `search` | Case-insensitive substring search in name, email, or role title |
| `department` | Case-insensitive department match |
| `is_active` | Filter by `true` or `false` |
| `page` | Page number; defaults to `1` |
| `page_size` | Items per page; defaults to `10`, maximum `100` |

The health endpoint is `GET /health`. It checks database connectivity and does not require authentication.

## Tests

Run the test suite from the project root:

```powershell
pytest -v
```

`pytest.ini` adds the project root to Python's import path so the `pytest` console command can import `app`. The test fixtures use an in-memory SQLite database and test credentials rather than the local PostgreSQL database.

## Project layout

```text
app/
  core/        Password hashing and JWT authentication
  models/      SQLAlchemy database models
  routers/     Authentication and employee HTTP endpoints
  schemas/     Pydantic request and response models
  services/    Employee database operations
  config.py    Environment-based settings
  database.py  SQLAlchemy engine, session, and base class
  main.py      FastAPI application and health endpoint
tests/
  conftest.py
  test_employees.py
```

For explanations of the Python techniques used in these modules, see [pythonstudy.md](./pythonstudy.md).
