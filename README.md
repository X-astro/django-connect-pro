# ConnectPro (Django Mock LinkedIn)

Modern networking and messaging app built with Django. Users join as either a **client** or **developer**, curate a profile, discover matches, exchange connection requests with daily limits tied to membership, chat in real time, and upgrade plans through a simple PayPal checkout flow.

## Features
- Email and Google login via `django-allauth`; forced role selection for social signups.
- Profile pages with headline, bio, skills, experience, location, avatar upload, and profile view counts.
- Discovery page to search the opposite role, send/accept/decline connection requests, and see remaining daily quota (free: 2, plus: 5, pro: unlimited).
- Inbox with per-user threads and message history; quick redirects from profiles to chat.
- Membership picker (Free/Plus/Pro) with PayPal order capture; plan changes stored as `SubscriptionEvent` records.
- Background notifications for incoming connection requests (Celery task + Redis channel layer ready for Channels).

## Tech Stack
- Django 5.2 (ASGI-ready) with Channels, Daphne, and Celery.
- PostgreSQL for persistence (see `config/settings.py`).
- Redis for Celery broker/result backend and channel layers.
- django-allauth for auth + Google provider; python-dotenv for local environment loading.
- Tailwind-inspired custom CSS in `static/css/styles.css` and Django templates under `templates/`.

## Quick Start
Prerequisites: Python 3.11+, PostgreSQL, Redis, and a PayPal client ID for the subscription UI (sandbox is fine).

1) Clone and install deps
```bash
python -m venv .venv
source .venv/bin/activate
pip install Django==5.2.8 django-allauth daphne channels channels-redis celery redis psycopg2-binary python-dotenv pillow
```
If you already maintain a dependency file in your environment, install from there instead.

2) Configure environment
Create a `.env` in the project root:
```bash
SECRET_KEY=dev-secret
DEBUG=True

# Postgres
DB_NAME=connectpro
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

# Integrations
REDIS_URL=redis://localhost:6379/0
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_SECRET_KEY=your-google-client-secret
PAYPAL_CLIENT_ID=your-paypal-client-id
```

3) Prep the database
```bash
python manage.py migrate
python manage.py createsuperuser  # optional admin access
```

4) Run the stack (separate shells or a process manager)
```bash
# Django (ASGI runserver will use Daphne)
python manage.py runserver 0.0.0.0:8000

# Celery worker for connection notifications
celery -A config worker -l info
```
Ensure Redis is running before starting Celery and the app.

## App Map
- Auth: `/login/`, `/signup/`, `/logout/`, `/select-role/`
- Dashboard landing: `/`
- Networking: `/discover/`, `/incoming-requests/`, `/connections/`, `/profile/` (and `/profile/<id>/`)
- Messaging: `/messages/` → inbox, `/messages/thread/<id>/send/`
- Billing: `/billing/subscription/` (plan picker), `/billing/api/subscription/activate/` (PayPal webhook-equivalent POST)

## Development Notes
- Default `SITE_ID` is 1 for allauth; adjust in Django admin if needed.
- Uploaded media writes to `media/`; static assets live in `static/`.
- Channel layer falls back to in-memory when `REDIS_URL` is absent, so development still works without Redis (Celery will still need Redis for asynchronous tasks).
- A sample SQLite DB is present (`db.sqlite3`), but runtime settings target PostgreSQL; swap `DATABASES` in `config/settings.py` if you prefer SQLite for local use.

## Testing & Linting
Basic Django test runner works:
```bash
python manage.py test
```
Add tests under each app’s `tests.py` as you extend the platform. For background tasks, start Redis so Celery-related tests do not hang.
