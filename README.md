# PessaPay Backend

Django + DRF + PostgreSQL backend for the PessaPay fintech platform. Implements the API contract consumed by the PessaPay frontend (`shared/services/api.ts`).

## Tech Stack

- Django 5 + Django REST Framework
- PostgreSQL (double-entry ledger, `DECIMAL` money)
- SimpleJWT (access + refresh) — phone + PIN auth, OTP onboarding
- drf-spectacular (OpenAPI 3 docs)
- Mock provider adapters for SMS/OTP, mobile money, and bill aggregation

## MVP Scope

Implemented modules:

- **Auth** — OTP send/verify, phone+PIN login, token refresh/revoke, PIN change
- **Profile & KYC** — profile, KYC status + document upload, devices
- **Wallets** — wallets, statement, immutable double-entry ledger
- **Transactions** — transfer / add-money / cash-out (idempotent, atomic), list, detail
- **Bills** — categories, billers, validate, pay, history
- **Notifications** — list, mark read
- **Admin** (`/admin/*`, staff-only) — dashboard, users + KYC decisions, freeze, transactions reverse/flag, merchants, disputes, AML alerts, audit logs

Later phases (cross-border/FX, lending, savings groups, liquidity pools, trade finance, insurance) are designed for but not built in the MVP.

## Conventions

- **Base path:** `/api/v1`
- **Success envelope:** `{ "success": true, "data": ..., "meta"?: {...} }`
- **Error envelope:** `{ "success": false, "error": { "code", "message", "field_errors"? } }`
- **Auth header:** `Authorization: Bearer <access_token>`
- **Idempotency:** money-moving endpoints require an `idempotency_key`; retries replay the original response.

## Project Layout

```text
config/         settings (base/dev/prod), urls, wsgi/asgi
common/         envelope renderer, exception handler, pagination, idempotency, money, permissions
providers/      mock integrations (sms, mobile_money, bills)
apps/
  accounts/     User (phone+PIN), OTP, devices, KYC, auth + profile endpoints
  wallets/      Wallet + LedgerEntry, posting services
  transactions/ Transaction + IdempotencyRecord, transfer/add/cashout services
  bills/         bill categories, billers, payments
  notifications/ user notifications
  adminpanel/   admin dashboard + compliance endpoints
tests/          pytest integration tests
```

## Getting Started

Requires Python 3.11+ and PostgreSQL.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # adjust DATABASE_URL / SECRET_KEY

createdb pessapay
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed          # demo data; demo PIN = 1234
.venv/bin/python manage.py runserver
```

If Postgres is not running (Homebrew):

```bash
/opt/homebrew/opt/postgresql@14/bin/pg_ctl -D /opt/homebrew/var/postgresql@14 -l /opt/homebrew/var/postgresql@14/server.log start
```

## API Docs

- Swagger UI: `http://localhost:8000/api/docs/`
- ReDoc: `http://localhost:8000/api/redoc/`
- Raw schema: `http://localhost:8000/api/schema/`

## Connecting the Frontend

Point the frontend at this server:

```text
# pessa-pay-frontend/.env
VITE_API_URL=http://localhost:8000/api/v1
```

Demo login: phone `+255712345678`, PIN `1234` (after running `seed`).

## Testing

```bash
.venv/bin/python -m pytest
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | dev placeholder |
| `DEBUG` | Debug mode | `True` (dev) |
| `DATABASE_URL` | Postgres DSN | `postgres://localhost:5432/pessapay` |
| `JWT_ACCESS_MINUTES` | Access token lifetime | `30` |
| `JWT_REFRESH_DAYS` | Refresh token lifetime | `14` |
| `OTP_TTL_SECONDS` | OTP validity window | `300` |
| `OTP_DEBUG_RETURN_CODE` | Return OTP in response (dev only) | `True` |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins | — |

## Security Notes

- PINs and OTPs are stored hashed (never plaintext); money math uses `DECIMAL`.
- Ledger postings use `select_for_update` row locks inside atomic transactions.
- `OTP_DEBUG_RETURN_CODE` must be `False` in production.
- Use the `config.settings.prod` settings module in production (HSTS, secure cookies, SSL redirect).
- Swap mock providers in `providers/` for real adapters before going live.
