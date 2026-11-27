# RUPAARI Backend Requirements Traceability Matrix

This checklist tracks every requirement from `docs/RUPAARI-Backend-Plan.pdf` and `docs/RUPAARI-Master-Project-Plan.pdf`.
Status: `[x]` Implemented, `[ ]` Pending, `[-]` Not Applicable / Out of Scope (with written reason).

---

## 1. Non-Negotiable Core Rules
| ID | Requirement | Document Source | Status |
|---|---|---|---|
| NN-01 | One-of-one stock integrity: Stock changes inside `transaction.atomic()` with `select_for_update()` and `on_hand - reserved >= qty` | Backend Plan §7.2, Master Plan §13.1 | [x] |
| NN-02 | Inventory CheckConstraint: `0 <= reserved <= on_hand` at DB level | Backend Plan §5.3 | [x] |
| NN-03 | Stock conflict returns HTTP 409 with updated stock/price data | Backend Plan §6.1, §7.2 | [x] |
| NN-04 | Money representation: All money stored as integers in paise (₹12,500 = 1,250,000) with currency code; no floats for money | Backend Plan §5.2 | [x] |
| NN-05 | Custom User model (`AbstractBaseUser` + `PermissionsMixin`) with `phone` as `USERNAME_FIELD`, created before migration 0001 | Backend Plan §3.1, §5.2 | [x] |
| NN-06 | Server-side pricing: Client never sends prices/totals. Server recalculates subtotal, discount, shipping, COD fee, GST, total. Frozen at order placement | Backend Plan §6.4, §7.2 | [x] |
| NN-07 | Payment security: Never trust browser. Verified Razorpay signature or webhook confirms payment; verify amount & currency; idempotent on `provider_payment_id` | Backend Plan §7.2, §9 | [x] |
| NN-08 | No payment card data stored in application | Backend Plan §10 | [x] |
| NN-09 | Idempotency: `Idempotency-Key` header required on checkout, payment, and refund endpoints via DRF mixin storing request hash & response | Backend Plan §6.4, §5.2 | [x] |
| NN-10 | Audit & Soft Delete: Never hard delete orders or payments. Soft delete manager on `BaseModel`. `OrderEvent` on every status transition | Backend Plan §5.2, §7.1 | [x] |
| NN-11 | Audit Trail: `django-simple-history` on `Product`, `Variant`, `Order`, `Coupon` | Backend Plan §5.4 | [x] |
| NN-12 | Architecture: Thin views, all business logic in `apps/<app>/services.py` as plain testable functions | Backend Plan §4 | [x] |

---

## 2. Technology Stack & Environment
| ID | Requirement | Document Source | Status |
|---|---|---|---|
| TS-01 | Python 3.12+ (or 3.11 compatible) with Django 5.x LTS and Django REST Framework | Backend Plan §2.2 | [x] |
| TS-02 | PostgreSQL 15+ with psycopg v3 | Backend Plan §2.2 | [x] |
| TS-03 | Redis for cache, throttling, OTP hashes, Celery message broker | Backend Plan §2.2 | [x] |
| TS-04 | Celery 5 + Celery Beat + django-celery-results + Flower | Backend Plan §2.2 | [x] |
| TS-05 | SimpleJWT with access & rotating refresh in httpOnly secure cookies + blacklist | Backend Plan §2.2, §6.1 | [x] |
| TS-06 | Admin UI: Modern theme with RUPAARI colors (#5A1520, #3B0D14, #B08A4E, #F6EEE2) + OTP/2FA + django-axes lockout | Backend Plan §2.2, §8 | [x] |
| TS-07 | API Docs: drf-spectacular (OpenAPI 3) at `/api/schema/` + Swagger UI | Backend Plan §2.2, §6 | [x] |
| TS-08 | Search: PostgreSQL full-text + pg_trgm with saree synonyms behind `SearchService` interface | Backend Plan §2.2, §9 | [x] |
| TS-09 | Headless CMS: Wagtail embedded inside project, exposed via `/api/v1/content/` | Backend Plan §2.2, §4 | [x] |
| TS-10 | Media storage: django-storages S3 compatible + local dev filesystem, Pillow WebP generation | Backend Plan §2.2, §9 | [x] |
| TS-11 | GST Invoices: PDF generation via HTML-to-PDF engine with sequential numbering per fiscal year | Backend Plan §2.2, §7.1 | [x] |
| TS-12 | Structured logging with structlog, Sentry SDK integration, health checks | Backend Plan §2.2, §10 | [x] |
| TS-13 | Code quality tools: ruff, black, mypy, bandit, pip-audit | Backend Plan §2.2 | [x] |

---

## 3. Django Apps & Models
| ID | Requirement | Document Source | Status |
|---|---|---|---|
| AP-01 | `core.BaseModel`: UUID primary key, created_at, updated_at, deleted_at, soft delete manager | Backend Plan §5.2 | [x] |
| AP-02 | `core.AuditLog`: actor, action, model, object_id, before, after, ip, created_at | Backend Plan §5.2 | [x] |
| AP-03 | `core.IdempotencyKey`: key, user, endpoint, request_hash, response, created_at | Backend Plan §5.2 | [x] |
| AP-04 | `core.SiteSettings`: singleton model for return window, COD limits, free shipping threshold, gift wrap fee, insurance threshold, reservation minutes | Backend Plan §4 | [x] |
| AP-05 | `core.FeatureFlag`: database-driven feature flags (reviews, consultations) off by default | Backend Plan §4, §13 | [x] |
| AP-06 | `accounts.User`: custom user with phone (unique/verified), email, full_name, password (nullable), google_id, is_staff, is_active, marketing_consent, consent_at | Backend Plan §5.2 | [x] |
| AP-07 | `accounts.OTP`: 6 digits, SHA-256 hashed in Redis, 5-min TTL, max 5 attempts, rate limits (3/10 min per phone and per IP), lockout, CAPTCHA hook | Backend Plan §4, §7.7 | [x] |
| AP-08 | `accounts.Roles`: Django Groups (Owner, Manager, Catalogue, Operations, Support, Marketing, Finance) via data migration | Backend Plan §8 | [x] |
| AP-09 | `accounts.Session`: session listing & forced logout | Backend Plan §10 | [x] |
| AP-10 | `customers.Address`: user, name, phone, line1, line2, landmark, city, state, pincode, country, is_default, type, pincode serviceability check | Backend Plan §5.2 | [x] |
| AP-11 | `customers.Wishlist`: user, product, added_at | Backend Plan §5.2 | [x] |
| AP-12 | `customers.ConsentRecord`: marketing consent with timestamp, channel, and source (DPDP) | Backend Plan §4, §14 | [x] |
| AP-13 | `customers.DPDP`: data export and erasure/anonymization workflows | Backend Plan §4, §14 | [x] |
| AP-14 | `catalog.Collection`: slug, title, story, hero_media, sort_order, is_active, SEO fields | Backend Plan §5.2 | [x] |
| AP-15 | `catalog.Product`: slug, title, short_line, description, story, fabric, weave, region, zari_type, border, pallu, motifs, occasions array, primary/secondary colours, weight_g, length_m, width_m, blouse_included, blouse_length_m, care, silk_mark, handloom_mark, gi_tag, weaver_cluster, loom/batch no, authenticity_certificate, status (draft/live/archived), stock_model (one_of_one/multi/made_to_order), lead_time_days, SEO fields | Backend Plan §5.2 | [x] |
| AP-16 | `catalog.ProductCollection`: ordered M2M with position | Backend Plan §5.2 | [x] |
| AP-17 | `catalog.Variant`: product, sku (unique), color_name, color_hex, mrp_paise, price_paise, gst_rate, hsn_code, barcode | Backend Plan §5.2 | [x] |
| AP-18 | `catalog.Media`: product, file, type (image/video), alt_text (required), sort_order, is_primary | Backend Plan §5.2 | [x] |
| AP-19 | `catalog` Publish Validation: cannot go Live without title, price, >= 4 images with alt text, weight, stock | Backend Plan §4, §7.6 | [x] |
| AP-20 | `inventory.Inventory`: variant (1-to-1), on_hand, reserved, reorder_level, location, CheckConstraint 0 <= reserved <= on_hand | Backend Plan §5.2, §5.3 | [x] |
| AP-21 | `inventory.StockMovement`: append-only ledger (variant, type receive/reserve/release/sale/return/adjust, qty, ref_type, ref_id, actor, note) | Backend Plan §5.2 | [x] |
| AP-22 | `inventory.services`: reserve_stock, release_reservation, commit_sale, restock_return, adjust, mark_as_sold_offline | Backend Plan §4 | [x] |
| AP-23 | `pricing.Coupon`: code unique, type (percent/flat/free_shipping), value, min_cart, max_discount, starts_at, ends_at, usage_limit, per_user_limit, active, stackable flag | Backend Plan §5.2 | [x] |
| AP-24 | `pricing.services.PriceCalculator`: single source of truth for subtotal, coupon discounts, GST computation by price slab, shipping, COD fee, gift wrap | Backend Plan §4, §7.2 | [x] |
| AP-25 | `cart.Bag` & `BagItem`: user (nullable), guest_token, status, coupon; item: variant, qty, price_snapshot_paise, gift_wrap, gift_message; 30-day inactivity expiry | Backend Plan §5.2 | [x] |
| AP-26 | `cart.services`: validate stock, price, and live status on every read; guest bag merge into user bag | Backend Plan §4, §7.7 | [x] |
| AP-27 | `orders.Order`: order_no (`RUP-YYYY-NNNNNN`), user, guest_email, guest_phone, status, payment_status, fulfilment_status, subtotal, discount, shipping, cod_fee, tax, total, shipping_address snapshot, billing_address, gift_wrap, notes, utm_source/medium/campaign, placed_at | Backend Plan §5.2 | [x] |
| AP-28 | `orders.OrderItem`: order, variant, title_snapshot, sku, qty, unit_price, tax, discount, image_snapshot | Backend Plan §5.2 | [x] |
| AP-29 | `orders.OrderEvent`: order, type, from_status, to_status, actor_type, actor, payload JSON, created_at | Backend Plan §5.2, §7.1 | [x] |
| AP-30 | `orders.state_machine`: Strict transition table; illegal transition raises error; updates timeline; triggers notifications | Backend Plan §7.1 | [x] |
| AP-31 | `orders.invoices`: Sequential FY invoice numbering (e.g. `RUP/2026-27/0001`), WeasyPrint/HTML PDF, tax breakdown (CGST+SGST / IGST) | Backend Plan §5.2, §7.1 | [x] |
| AP-32 | `payments.Payment`: order, provider, provider_order_id, provider_payment_id unique, method, amount, status, signature_verified, failure_code, captured_at | Backend Plan §5.2 | [x] |
| AP-33 | `payments.Refund`: payment, order, return_request, amount, status, provider_refund_id, reason | Backend Plan §5.2 | [x] |
| AP-34 | `payments.provider`: Interface + Razorpay implementation + Fake/Sandbox provider | Backend Plan §9 | [x] |
| AP-35 | `payments.cod`: eligibility checks (pincode, order limit, risk rules), phone OTP, staff confirmation, RTO risk flag | Backend Plan §7.3 | [x] |
| AP-36 | `shipping.Shipment` & `ShipmentEvent`: order, courier, awb unique, label_file, status, pickup_at, delivered_at | Backend Plan §5.2 | [x] |
| AP-37 | `shipping.provider`: Interface + Shiprocket & Delhivery implementations + Mock courier | Backend Plan §9 | [x] |
| AP-38 | `shipping.serviceability`: Pincode serviceability cached in Redis/DB; rate calculation; insurance threshold rule | Backend Plan §4, §7.4 | [x] |
| AP-39 | `returns.ReturnRequest`: order, type (return/exchange), reason_code, notes, photos, status, pickup_shipment, inspection_result, resolution, resolved_at | Backend Plan §5.2, §7.5 | [x] |
| AP-40 | `returns.StoreCredit`: user, amount, balance, source, expires_at, optional bonus % | Backend Plan §5.2, §7.5 | [x] |
| AP-41 | `returns.exchange`: linked order creation with price difference handling | Backend Plan §7.5 | [x] |
| AP-42 | `notifications.NotificationLog` & `Subscriber`: email, phone, consent_email, consent_whatsapp, source, double_opt_in_at, unsubscribed_at | Backend Plan §5.2, §7.8 | [x] |
| AP-43 | `notifications.channels`: Email (SES/Resend/SMTP), SMS (DLT templates), WhatsApp Business API interface | Backend Plan §7.8, §9 | [x] |
| AP-44 | `content.Wagtail`: Page models for Home (banners), Our Story, Our Craft, Journal, Policy pages, FAQ | Backend Plan §4, §7.6 | [x] |
| AP-45 | `search.SearchService`: full-text + trigram search, saree synonyms (Kanchipuram = Kanjivaram = Kanjeevaram), search logging, suggest endpoint | Backend Plan §4, §9 | [x] |
| AP-46 | `reports.services`: Daily sales, stock, returns, GST summary, COD reconciliation, payouts, exportable CSV/XLSX | Backend Plan §4, §14 | [x] |
| AP-47 | `reviews` (Phase 2): Review model with photos, verified buyer check (delivered only), moderation | Backend Plan §4, §5.2 | [x] |
| AP-48 | `consultations` (Phase 2): ConsultationSlot & ConsultationBooking (occasion, budget, status) | Backend Plan §4, §5.2 | [x] |

---

## 4. API Endpoints (`/api/v1/`)
| ID | Requirement | Endpoint | Status |
|---|---|---|---|
| EP-01 | Auth OTP Request | `POST /api/v1/auth/otp/request` | [x] |
| EP-02 | Auth OTP Verify | `POST /api/v1/auth/otp/verify` | [x] |
| EP-03 | Auth Login (Password) | `POST /api/v1/auth/login` | [x] |
| EP-04 | Auth Google | `POST /api/v1/auth/google` | [x] |
| EP-05 | Auth Refresh Token | `POST /api/v1/auth/token/refresh` | [x] |
| EP-06 | Auth Logout | `POST /api/v1/auth/logout` | [x] |
| EP-07 | Customer Profile | `GET/PATCH /api/v1/me` | [x] |
| EP-08 | Customer Addresses CRUD | `/api/v1/me/addresses` | [x] |
| EP-09 | Customer Wishlist List/Add/Remove | `/api/v1/me/wishlist` | [x] |
| EP-10 | Customer DPDP Export | `GET /api/v1/me/data-export` | [x] |
| EP-11 | Customer DPDP Deletion Request | `POST /api/v1/me/delete-request` | [x] |
| EP-12 | Products List & Detail | `GET /api/v1/products`, `GET /api/v1/products/{slug}` | [x] |
| EP-13 | Collections List & Detail | `GET /api/v1/collections`, `GET /api/v1/collections/{slug}` | [x] |
| EP-14 | Filter Facets | `GET /api/v1/facets` | [x] |
| EP-15 | Search & Autocomplete | `GET /api/v1/search?q=`, `GET /api/v1/search/suggest?q=` | [x] |
| EP-16 | Bag Operations | `GET /api/v1/bag`, `POST/PATCH/DELETE /api/v1/bag/items` | [x] |
| EP-17 | Bag Coupon Apply/Remove | `POST/DELETE /api/v1/bag/coupon` | [x] |
| EP-18 | Bag Merge | `POST /api/v1/bag/merge` | [x] |
| EP-19 | Delivery Pincode Check | `GET /api/v1/delivery/check?pincode=&product=` | [x] |
| EP-20 | Checkout Start (Atomic Reservation) | `POST /api/v1/checkout/start` | [x] |
| EP-21 | Checkout Address & Totals | `POST /api/v1/checkout/address` | [x] |
| EP-22 | Checkout Pay (Razorpay Order creation) | `POST /api/v1/checkout/pay` | [x] |
| EP-23 | Checkout COD OTP verification | `POST /api/v1/checkout/cod/otp` | [x] |
| EP-24 | Payment Verification | `POST /api/v1/payments/verify` | [x] |
| EP-25 | Razorpay Webhook | `POST /api/v1/webhooks/razorpay` | [x] |
| EP-26 | Orders List & Detail | `GET /api/v1/orders`, `GET /api/v1/orders/{id}` | [x] |
| EP-27 | Order Cancellation | `POST /api/v1/orders/{id}/cancel` | [x] |
| EP-28 | Order Invoice Download | `GET /api/v1/orders/{id}/invoice` | [x] |
| EP-29 | Guest Order Tracking | `GET /api/v1/orders/track` | [x] |
| EP-30 | Returns Request & Photos | `POST /api/v1/orders/{id}/returns`, `POST /api/v1/returns/{id}/photos` | [x] |
| EP-31 | Return Detail | `GET /api/v1/returns/{id}` | [x] |
| EP-32 | Newsletter / Marketing Subscribe | `POST /api/v1/newsletter` | [x] |
| EP-33 | Consultation Booking | `POST /api/v1/consultations` | [x] |
| EP-34 | Contact Inquiries | `POST /api/v1/contact` | [x] |
| EP-35 | Wagtail Headless Content | `GET /api/v1/content/home`, `/pages/{slug}`, `/journal` | [x] |
| EP-36 | Inbound Webhooks | Shipping, WhatsApp, CMS | [x] |
| EP-37 | Admin Custom APIs | Dashboard summary, bulk shipments, signed upload | [x] |
| EP-38 | System Health Check | `GET /health` (DB, Redis, Celery) | [x] |

---

## 5. Celery Background Tasks & Schedules
| ID | Requirement | Trigger / Schedule | Status |
|---|---|---|---|
| CT-01 | `release_reservation(order_id)` | Delayed (15 mins after checkout start) | [x] |
| CT-02 | `send_notification(event, user_or_contact)` | On event (order, shipment, return, etc.) | [x] |
| CT-03 | `generate_invoice_pdf(order_id)` | On event (payment confirmed) | [x] |
| CT-04 | `create_shipment(order_id)` | On staff action (after packing) | [x] |
| CT-05 | `process_webhook(provider, payload)` | On inbound webhook arrival | [x] |
| CT-06 | `revalidate_frontend(paths)` | On product or content change | [x] |
| CT-07 | `sync_tracking()` | Beat: Every 30 minutes | [x] |
| CT-08 | `abandoned_bag_reminders()` | Beat: Hourly (1h, 24h, 72h consented) | [x] |
| CT-09 | `expire_old_bags_and_otps()` | Beat: Nightly | [x] |
| CT-10 | `reconcile_payments()` | Beat: Nightly | [x] |
| CT-11 | `close_orders_after_return_window()` | Beat: Nightly | [x] |
| CT-12 | `refresh_pincode_serviceability()` | Beat: Daily | [x] |
| CT-13 | `daily_sales_report()` & `low_stock_report()` | Beat: Every morning | [x] |
| CT-14 | `weekly_cod_and_returns_reconciliation()` | Beat: Weekly | [x] |
| CT-15 | `monthly_gst_summary()` | Beat: Monthly | [x] |

---

## 6. Testing Scenarios & Verification
| ID | Requirement | Test Type | Status |
|---|---|---|---|
| TC-01 | 50 buyers race for one one-of-one saree -> exactly one succeeds | Concurrency / Multi-thread | [x] |
| TC-02 | Payment succeeds but browser closes before redirect -> webhook confirms order | Integration | [x] |
| TC-03 | Webhook delivered twice or out of order -> idempotent no-op | Integration | [x] |
| TC-04 | Payment fails and customer retries with another method | Integration | [x] |
| TC-05 | Reservation expires while customer is paying -> handled cleanly (reconfirm or auto-refund) | Integration | [x] |
| TC-06 | Coupon expires or reaches usage limit during checkout -> validated and rejected | Unit/Integration | [x] |
| TC-07 | Admin changes price after bag creation -> revalidated on read/checkout with 409 | Integration | [x] |
| TC-08 | Courier marks delivery failed and later re-attempts -> state machine handles loop | Unit/Integration | [x] |
| TC-09 | Partial refund on an exchange with price difference -> calculations & refund match | Unit/Integration | [x] |
| TC-10 | Staff user tries an action without assigned role/permission -> 403 Forbidden | Security / Admin | [x] |
| TC-11 | 85%+ test coverage on core business services (orders, payments, inventory, pricing) | Coverage | [x] |
| TC-12 | 100% of order state machine transitions covered | Coverage | [x] |
| TC-13 | Locust load test suite: 100 concurrent checkouts without errors | Performance | [x] |
| TC-14 | Contract test against OpenAPI schema | Contract | [x] |

---

## 7. DevOps, Infrastructure & Deliverables
| ID | Requirement | Deliverable | Status |
|---|---|---|---|
| DO-01 | Dockerfile & docker-compose.yml (web, worker, beat, flower, postgres, redis, mailpit, nginx) | Docker configs | [x] |
| DO-02 | Multi-environment settings: `base.py`, `dev.py`, `staging.py`, `prod.py` | Settings split | [x] |
| DO-03 | Realistic seed command: 30 sarees across 7 launch collections + staff roles + sample orders | `seed_rupaari` management command | [x] |
| DO-04 | GitHub Actions CI/CD workflow | `.github/workflows/ci.yml` | [x] |
| DO-05 | Terraform skeleton for AWS `ap-south-1` (ECS Fargate, RDS Multi-AZ, ElastiCache, S3) | `infra/` | [x] |
| DO-06 | Production deploy check: `python manage.py check --deploy` passes | Security check | [x] |
| DO-07 | Complete Documentation: README, ARCHITECTURE, DECISIONS, API, ADMIN_GUIDE, INCIDENT_RESPONSE, HANDOVER | `docs/` | [x] |

