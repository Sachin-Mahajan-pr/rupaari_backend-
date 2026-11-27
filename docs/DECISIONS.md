# RUPAARI Backend — Architecture & Implementation Decisions

This document records technical and design decisions made during the architecture and engineering of RUPAARI, along with the one-line reason for each decision.

| # | Decision | One-line Reason |
|---|---|---|
| D-001 | Phone number as `USERNAME_FIELD` in custom `accounts.User` model | Matches Indian consumer shopping patterns where mobile number with SMS OTP is the primary identity. |
| D-002 | Store all monetary values as integer paise (e.g. ₹12,500 = 1250000) | Prevents floating-point precision loss and rounding discrepancies in discounts, GST, and gateway verification. |
| D-003 | Database-level `CheckConstraint(0 <= reserved <= on_hand)` and `select_for_update()` | Guarantees stock integrity and prevents overselling of one-of-one South Indian silk sarees. |
| D-004 | Idempotency keys required on checkout, payment, and refund endpoints | Prevents duplicate orders, double payments, and duplicate refunds on client retries or network drops. |
| D-005 | Soft deletion on all entities inheriting `core.BaseModel` | Preserves financial and order audit trails required for Indian tax (GST) and consumer protection compliance. |
| D-006 | Strict finite state machine in `orders/services.py` with `OrderEvent` logging | Enforces legal order transitions while creating an immutable audit and customer tracking timeline. |
| D-007 | Thin views and thick service functions in `apps/<app>/services.py` | Allows business logic reuse across REST API, Django Admin actions, and Celery background workers. |
| D-008 | Plug-and-play provider interfaces for Payment, Shipping, and Messaging | Decouples business logic from specific vendors (Razorpay, Shiprocket, Gupshup) and enables mock testing in local dev. |
| D-009 | PostgreSQL Full-Text Search with `pg_trgm` and saree synonyms mapping | Delivers typo-tolerant multilingual saree search without adding infrastructure overhead during MVP launch. |
| D-010 | Headless Wagtail CMS integrated into the same Django monolith | Empowers non-technical brand teams to curate editorial stories and banners with shared database transactions. |
| D-011 | Fallback HTML-to-PDF invoice rendering engine (with WeasyPrint support) | Ensures robust GST tax invoice generation locally on Windows and in lightweight Linux containers without heavy native library friction. |
| D-012 | SimpleJWT in httpOnly, Secure, SameSite cookies with Redis token blacklisting | Mitigates XSS token theft while providing fast stateless verification and controlled instant logout. |
| D-013 | Rate-limiting and Redis-hashed OTP verification with IP and phone throttles | Prevents SMS OTP bombing, brute-force attacks, and infrastructure abuse. |
| D-014 | Feature flags for Phase 2 capabilities (Reviews, Consultations) | Keeps the codebase unified while enabling progressive rollouts via database toggles. |
| D-015 | Configurable `SiteSettings` singleton in Django Admin | Eliminates hard-coded operational constants (return window, COD thresholds, reservation timeouts). |

