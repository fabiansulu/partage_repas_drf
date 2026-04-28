# Partage Repas — Backend API

Production-ready REST + WebSocket API for a home-made meal marketplace.  
Connects cooks (sellers), buyers, delivery persons, shop owners and admins.

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12+ |
| Framework | Django 5.0 + Django REST Framework 3.15 |
| Database | PostgreSQL 16 + PostGIS 3.4 |
| Cache / Queue | Redis 7 |
| Async tasks | Celery 5 + django-celery-beat |
| WebSocket | Django Channels 4 + channels-redis |
| Auth | JWT (SimpleJWT) + Google / Facebook / Apple OAuth2 |
| Payments | Stripe (PaymentIntent + Connect) |
| Push notif | Firebase Admin SDK (FCM) |
| Storage | AWS S3 (production) / local (development) |
| API docs | drf-spectacular (Swagger + ReDoc) |
| Reverse proxy | Nginx |
| Containerisation | Docker + Docker Compose |

---

## Project structure

```
partage_repas/
├── apps/
│   ├── accounts/        # Auth, JWT, OAuth2, profiles, addresses
│   ├── meals/           # Catalogue, categories, last-minute, subscriptions
│   ├── orders/          # Cart, order FSM, audit trail
│   ├── payments/        # Stripe PaymentIntent, Connect, webhooks, refunds
│   ├── delivery/        # GPS tracking, assignment, WebSocket broadcast
│   ├── shops/           # Physical shops & products
│   ├── reviews/         # Polymorphic ratings (meal / seller / shop)
│   ├── notifications/   # FCM push + in-app notifications
│   ├── messaging/       # Real-time WebSocket chat
│   ├── promotions/      # Promo codes + loyalty points
│   └── admin_dashboard/ # KPIs, audit logs, dispute management
├── config/
│   ├── settings/        # base / dev / prod
│   ├── urls.py          # Main URL router
│   ├── asgi.py          # Channels + HTTP routing
│   ├── wsgi.py
│   └── celery.py        # Celery app + periodic tasks
├── core/                # Shared utilities (models, permissions, pagination, exceptions)
├── nginx/               # Nginx config
├── templates/emails/    # HTML + TXT email templates
└── tests/               # Pytest test suite
```

---

## Quick start (Docker)

### 1. Clone & configure

```bash
git clone https://github.com/your-org/partage_repas.git
cd partage_repas
cp .env.example .env
# Fill in your secrets in .env
```

### 2. Start development environment

```bash
docker compose -f docker-compose.dev.yml up --build
```

This starts:
- `db` — PostGIS (port 5432)
- `redis` — Redis 7 (port 6379)
- `api` — Django dev server with hot-reload (port 8000)
- `celery_worker` — Celery worker
- `celery_beat` — Celery beat scheduler

### 3. Run migrations & create superuser

```bash
docker compose -f docker-compose.dev.yml exec api python manage.py migrate
docker compose -f docker-compose.dev.yml exec api python manage.py createsuperuser
```

### 4. Open API docs

- Swagger UI: http://localhost:8000/api/docs/
- ReDoc:       http://localhost:8000/api/redoc/
- Django Admin: http://localhost:8000/django-admin/

---

## Production deployment

```bash
docker compose up --build -d
```

The production stack additionally runs Nginx on port 80.

### Required environment variables

See `.env.example` for the full list. Key variables:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key (generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"`) |
| `DATABASE_URL` | `postgis://user:pass@host:5432/db` |
| `REDIS_URL` | `redis://redis:6379/0` |
| `STRIPE_SECRET_KEY` | Stripe secret key |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook signing secret |
| `AWS_ACCESS_KEY_ID` | AWS credentials for S3 |
| `AWS_SECRET_ACCESS_KEY` | |
| `AWS_STORAGE_BUCKET_NAME` | S3 bucket name |
| `FIREBASE_CREDENTIALS_PATH` | Path to Firebase service account JSON |
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` |

---

## Running tests

```bash
# Inside the container
docker compose -f docker-compose.dev.yml exec api pytest

# Locally (requires a running PostgreSQL with PostGIS)
pip install -r requirements.txt
pytest
```

---

## API overview

All endpoints are prefixed with `/api/v1/`.

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register/` | Create account |
| POST | `/auth/login/` | Get JWT tokens |
| POST | `/auth/logout/` | Blacklist refresh token |
| POST | `/auth/token/refresh/` | Refresh access token |
| GET/PATCH | `/auth/me/` | Current user profile |
| POST | `/auth/email/verify/` | Verify email |
| POST | `/auth/password/reset/` | Request password reset |
| POST | `/auth/password/reset/confirm/` | Confirm new password |

### Meals
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/meals/` | List meals (geo-filter, allergens, dietary) |
| POST | `/meals/` | Create meal (seller only) |
| GET | `/meals/<id>/` | Meal detail |
| POST | `/meals/<id>/favorite/` | Toggle favourite |
| GET/POST | `/meals/subscriptions/` | Weekly subscriptions |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/cart/` | View cart |
| POST | `/cart/add/` | Add item |
| POST | `/orders/` | Create order from cart |
| GET | `/orders/<id>/` | Order detail |
| PATCH | `/orders/<id>/status/` | Transition order status |

### Payments
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/payments/create-intent/` | Create Stripe PaymentIntent |
| POST | `/payments/webhook/` | Stripe webhook handler |
| POST | `/payments/connect/onboard/` | Seller Stripe Connect onboarding |

### WebSocket
| URL | Description |
|-----|-------------|
| `ws://host/ws/chat/<conversation_id>/` | Real-time chat |

WebSocket message format:
```json
{ "type": "chat.message", "content": "Bonjour !" }
```

---

## Architecture decisions

- **Single-seller cart**: A cart may only contain items from one seller at a time.
- **Order FSM**: State transitions are validated server-side via `ORDER_STATUS_TRANSITIONS`.
- **Stripe Connect**: Each seller has their own Express account; funds flow directly to sellers minus platform commission.
- **WebSocket auth**: Django Channels `AuthMiddlewareStack` validates the JWT token in the WebSocket handshake.
- **Atomic order creation**: `OrderService.create_order_from_cart()` runs in a single database transaction to prevent partial orders.
- **Promo code idempotency**: Usage is recorded atomically with `select_for_update` to prevent double redemption.
- **Webhook idempotency**: `StripeWebhookEvent` model with `get_or_create` prevents double-processing of the same event.
- **Soft deletes**: Meals and users use `SoftDeleteModel` so data is never permanently lost.
