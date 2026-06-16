# VendorPay API

A production-ready REST API for vendor payment and invoice management. Built with FastAPI, PostgreSQL, Redis, and Celery — fully containerised with Docker.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![Redis](https://img.shields.io/badge/Redis-7-red?logo=redis)

---

## Features

- **Vendor onboarding** — self-service registration, profile completion, and banking setup
- **Invoice lifecycle** — submit PDFs, track status through `submitted → reviewed → funding → paid`
- **Multi-region banking** — supports ACH (US), SWIFT (international), NIP (Nigeria), and PESALINK (Kenya)
- **Encrypted banking data** — routing and account numbers stored with Fernet symmetric encryption
- **JWT authentication** — access + refresh token pair with revocation support
- **Role-based access** — `vendor` and `admin` roles with separate route guards
- **Async task queue** — Celery + Redis for background processing
- **Audit logging** — every invoice status change is recorded with actor and timestamp
- **Auto migrations** — Alembic runs on container startup

---

## Tech Stack

| Layer | Technology |
|---|---|
| API framework | FastAPI |
| Database | PostgreSQL 15 |
| ORM | SQLAlchemy + Alembic |
| Auth | JWT (python-jose) |
| Encryption | cryptography (Fernet) |
| Task queue | Celery + Redis |
| Containerisation | Docker + Docker Compose |
| Runtime | Python 3.11, Uvicorn |

---

## Architecture

```
┌──────────────┐     ┌─────────────────────────────┐
│   Client     │────▶│  nginx (reverse proxy)       │
└──────────────┘     └────────────┬────────────────┘
                                  │
                     ┌────────────▼────────────┐
                     │  FastAPI (Uvicorn :8001) │
                     │  ├─ /api/auth            │
                     │  ├─ /api/vendors         │
                     │  ├─ /api/banking         │
                     │  └─ /api/invoices        │
                     └──────┬──────────┬────────┘
                            │          │
               ┌────────────▼──┐  ┌────▼──────────┐
               │  PostgreSQL   │  │  Redis         │
               │  (data store) │  │  (task broker) │
               └───────────────┘  └───────┬────────┘
                                          │
                                  ┌───────▼────────┐
                                  │  Celery Worker  │
                                  └────────────────┘
```

---

## Quick Start (Docker)

### 1. Clone the repo

```bash
git clone <repo-url>
cd vendorpay
```

### 2. Set up environment

```bash
cp .env.example .env
```

Generate the required secrets:

```bash
# SECRET_KEY
python -c "import secrets; print(secrets.token_hex(32))"

# ENCRYPTION_KEY (Fernet)
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Fill in `.env` with the generated values. The `DATABASE_URL` and Redis URLs work as-is for local Docker.

### 3. Start all services

```bash
docker compose up --build
```

This starts **API + Worker + PostgreSQL + Redis**, runs Alembic migrations automatically, and serves the API at:

```
http://localhost:8001
http://localhost:8001/docs    ← Swagger UI
http://localhost:8001/redoc   ← ReDoc
```

### 4. Seed the first admin

```bash
docker compose exec api python seed_admin.py
```

Default credentials (change immediately after first login):
- Email: `admin@vendorpay.com`
- Password: `changeme123`

---

## Running Without Docker

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env             # fill in DATABASE_URL for your local Postgres

alembic upgrade head

python seed_admin.py

uvicorn app.main:app --reload --port 8001
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `SECRET_KEY` | Yes | JWT signing secret |
| `ENCRYPTION_KEY` | Yes | Fernet key — encrypts banking account/routing numbers |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | Default: `60` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | Default: `7` |
| `CELERY_BROKER_URL` | Yes | Redis URL for Celery broker |
| `CELERY_RESULT_BACKEND` | Yes | Redis URL for Celery results |
| `CORS_ORIGINS` | No | Comma-separated allowed origins. Default: `http://localhost:3000` |
| `ROOT_PATH` | No | Set to your nginx sub-path prefix if serving under a path (e.g. `/api`). Leave blank for root. |

---

## API Reference

### Auth

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register a vendor account |
| POST | `/api/auth/login` | Public | Login — returns access + refresh token |
| POST | `/api/auth/refresh` | Public | Exchange refresh token for new pair |
| POST | `/api/auth/logout` | Auth | Revoke refresh token |
| POST | `/api/auth/change-password` | Auth | Change own password |
| POST | `/api/auth/admin/create` | Admin | Create a new admin user |

### Vendors

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/vendors/onboard` | Vendor | Complete onboarding profile |
| GET | `/api/vendors/profile` | Vendor | Get own profile |
| PATCH | `/api/vendors/profile` | Vendor | Update own profile |
| GET | `/api/vendors/dashboard` | Vendor | Own dashboard stats |
| GET | `/api/vendors/admin/dashboard` | Admin | Finance overview stats |
| GET | `/api/vendors/` | Admin | List all vendors |
| GET | `/api/vendors/{id}` | Admin | Get a single vendor |

### Banking

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/banking/setup` | Vendor | Set up banking info |
| GET | `/api/banking/` | Vendor | Get own banking info |
| PUT | `/api/banking/update` | Vendor | Update banking info |

Supported `country_type` values: `ACH` (US), `SWIFT` (international), `NIP` (Nigeria), `PESALINK` (Kenya).

### Invoices

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/invoices/submit` | Vendor (onboarded) | Submit invoice + PDF upload |
| GET | `/api/invoices/my` | Vendor | List own invoices |
| GET | `/api/invoices/my/{id}` | Vendor | Invoice detail + audit log |
| GET | `/api/invoices/my/{id}/pdf` | Vendor | Download own invoice PDF |
| GET | `/api/invoices/all` | Admin | List all invoices |
| GET | `/api/invoices/all/{id}` | Admin | Get any invoice detail |
| GET | `/api/invoices/all/{id}/pdf` | Admin | Download any invoice PDF |
| PATCH | `/api/invoices/{id}/approve` | Admin | Approve invoice |
| PATCH | `/api/invoices/{id}/reject` | Admin | Reject invoice |
| PATCH | `/api/invoices/{id}/fund` | Admin | Move to funding |
| PATCH | `/api/invoices/{id}/mark-paid` | Admin | Mark as paid |

---

## Invoice Status Flow

```
submitted ──▶ reviewed ──▶ funding ──▶ paid
                  │
                  ▼
              rejected / flagged
```

---

## Database Migrations

```bash
# Generate a migration after model changes
alembic revision --autogenerate -m "describe your change"

# Apply all pending migrations
alembic upgrade head

# Roll back one migration
alembic downgrade -1

# View history
alembic history
```

---

## Docker Reference

```bash
# Start all services (build if needed)
docker compose up --build

# Run in background
docker compose up -d --build

# Tail API logs
docker compose logs -f api

# Stop everything
docker compose down

# Full reset (drops database volume)
docker compose down -v

# Run a one-off command inside the container
docker compose exec api <command>
```

---

## Project Structure

```
vendorpay/
├── app/
│   ├── api/routes/        # Auth, vendors, banking, invoices
│   ├── core/              # Config, deps, encryption, security
│   ├── db/                # Session and base model
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic request/response schemas
│   ├── celery_app.py      # Celery configuration
│   └── main.py            # App entry point
├── alembic/               # Database migrations
├── uploads/               # Invoice PDF storage (gitignored)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── seed_admin.py
```

---

## License

MIT
