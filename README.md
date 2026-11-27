# RUPAARI Backend

> **"Rediscover Yourself"** — The complete, production-grade backend for RUPAARI, a luxury South Indian silk saree house specializing in authentic handloom Kanchipuram, Mysore crepe, Uppada jamdani, Gadwal, Pochampally ikat, Kasavu, and Chettinad weaves.

---

## Non-Negotiable Architectural Guarantees

1. **One-of-One Stock Integrity:** Many sarees have `stock = 1`. Double-selling is physically impossible at the database level: all reservations execute inside `transaction.atomic()` with `select_for_update()`, check `(on_hand - reserved) >= qty`, and are enforced by a database `CheckConstraint(0 <= reserved <= on_hand)`. Stock conflicts return `HTTP 409 Conflict`.
2. **Zero-Float Integer Money:** All monetary amounts are strictly recorded as integers in paise (`₹12,500 = 1250000`). No floats are permitted anywhere in pricing or calculations.
3. **Custom User Model:** Built on `AbstractBaseUser` + `PermissionsMixin` with phone (`E.164`) as `USERNAME_FIELD`, initialized before the first database migration.
4. **Server-Authoritative Pricing:** The frontend never submits prices or order totals. The server calculates subtotal, discounts, shipping, COD fees, intra-state CGST/SGST vs inter-state IGST, and freezes the totals upon checkout creation.
5. **Bank-Grade Payment Verification:** Client-side responses are never trusted. Payments are confirmed solely via verified Razorpay HMAC-SHA256 signatures or asynchronous webhooks. All webhooks are idempotent on `provider_payment_id`.
6. **Mandatory Idempotency:** The `Idempotency-Key` HTTP header is strictly enforced on all checkout creation, payment captures, and refunds. Duplicate payloads return cached responses without re-executing mutations.
7. **Full Auditability:** Soft-deletable records with `AuditLog` records, `OrderEvent` status transitions, and `django-simple-history` versioning.
8. **Thin Views / Rich Services:** Business logic lives exclusively within plain functions inside each domain's `services.py`.

---

## Quickstart (Under 10 Commands)

### Option A: Complete Docker Compose Stack (Recommended)

```bash
# 1. Clone repository
git clone https://github.com/rupaari/rupaari-backend.git && cd rupaari-backend

# 2. Configure environment
cp .env.example .env

# 3. Spin up PostgreSQL 16, Redis 7, Web (Gunicorn), Celery Worker, Beat, Flower & Mailpit
docker compose -f docker/docker-compose.yml up -d --build

# 4. Apply migrations
docker compose -f docker/docker-compose.yml exec web python manage.py migrate

# 5. Seed catalog (30 sarees across 7 launch collections, 7 staff roles, coupons)
docker compose -f docker/docker-compose.yml exec web python manage.py seed_rupaari

# 6. View running application:
# API & Swagger:     http://localhost:8000/api/schema/swagger/
# Unfold Admin:      http://localhost:8000/admin/
# Celery Flower:     http://localhost:5555/
# Mailpit Inbox:     http://localhost:8025/
```

### Option B: Local Python Virtual Environment

```bash
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows PowerShell (or source .venv/bin/activate on Linux/macOS)

# 2. Install dependencies
pip install -r requirements/dev.txt

# 3. Copy environment configuration
copy .env.example .env

# 4. Run migrations
python manage.py migrate

# 5. Seed launch catalog and staff roles
python manage.py seed_rupaari

# 6. Run development server
python manage.py runserver 8000
```

---

## Admin Credentials & Staff Roles

After running `seed_rupaari`, the following staff users are ready for testing with password: **`Rupaari@2026!`**:

| Phone Number | Staff Role | Responsibility |
|---|---|---|
| `+919840111111` | **Owner / Superuser** | Full administrative access, settings, DPDP erasure |
| `+919840222222` | **Catalogue Manager** | Product publishing (4+ photos, alt text, GI tags, certificate) |
| `+919840333333` | **Operations / Fulfilment** | Order packaging, AWB generation, manifest dispatch |
| `+919840444444` | **Support Specialist** | Customer inquiry, return inspection, store credit (+5%) |
| `+919840555555` | **Finance Lead** | GST tax invoices, COD remittance, daily gateway reconciliation |
| `+919840666666` | **Marketing Director** | Coupons, automatic offers, Wagtail Journal & craft stories |

The Django Unfold Admin interface is custom-themed in RUPAARI's brand palette:
- **Imperial Maroon:** `#5A1520`
- **Deep Maroon:** `#3B0D14`
- **Antique Gold:** `#B08A4E`
- **Cream / Pearl:** `#F6EEE2`

---

## Testing & Quality Assurance

### Run Unit & Scenario Test Suite with Coverage

```bash
# Run 29 comprehensive test scenarios with strict 80%+ coverage enforcement
pytest --cov=apps.orders.services --cov=apps.payments.services --cov=apps.inventory.services --cov=apps.pricing.services
```

### Run Concurrency & High-Traffic Load Tests (Locust)

```bash
# Run headless Locust simulation (100 concurrent buyers racing for 1 saree)
locust -f tests/locustfile.py --headless -u 100 -r 20 -t 1m --host http://localhost:8000
```

---

## Architecture & Modular Monolith

```
rupaari-backend/
├── config/              # Settings (base/dev/staging/prod), WSGI, ASGI, Celery, Master URLs
├── apps/
│   ├── core/           # BaseModel (UUID pk, soft delete), AuditLog, Idempotency, SiteSettings
│   ├── accounts/       # Custom User (phone E.164), Redis OTP, JWT httpOnly cookies, 7 Roles
│   ├── customers/      # Addresses, Wishlists, DPDP export & deletion requests
│   ├── catalog/        # 25+ South Indian saree specs, 4-photo publish validation, Redis facets
│   ├── inventory/      # Atomic reservation, select_for_update, CheckConstraint, Ledger
│   ├── pricing/        # Server-side paise math, GST 5%/12% slab, coupons, COD fees
│   ├── cart/           # Revalidation on read, bag expiry, guest bag merge
│   ├── orders/         # RUP-YYYY-NNNNNN, single transition state machine, GST invoices
│   ├── payments/       # Razorpay SDK, signature verification, webhooks, auto-refunds
│   ├── shipping/       # Multi-courier interface (Shiprocket/Delhivery), insurance > ₹25k
│   ├── returns/        # 7-day window, inspection workflow, store credit with +5% bonus
│   ├── notifications/  # WhatsApp, SMS, Email providers, DPDP consent tracking
│   ├── content/        # Wagtail headless CMS (Heritage story, craft glossary, journal)
│   ├── search/         # PostgreSQL full-text search with saree synonym expansion
│   ├── reviews/        # Phase 2: Verified buyer reviews with moderation
│   ├── consultations/  # Phase 2: Video bridal styling appointments
│   └── reports/        # Executive dashboard, monthly GST GSTR-1 summaries, sales CSVs
├── docker/             # Dockerfile, docker-compose.yml, nginx.conf
├── infra/              # Terraform AWS ap-south-1 (ECS Fargate, RDS Multi-AZ, ElastiCache, S3)
└── docs/               # OpenAPI spec, Architecture, Admin Guide, Incident Runbook, Checklist
```

