# RUPAARI REST API Reference (v1)

> **Base URL:** `/api/v1`  
> **Interactive Documentation:** `/api/schema/swagger/` (Swagger UI)  
> **Raw OpenAPI 3.0 Spec:** `/api/schema/` or [`docs/openapi_schema.yaml`](./openapi_schema.yaml)

---

## 1. Global Conventions & Headers

### Mandatory Headers

| Header | Format / Example | Applicable Endpoints | Description |
|---|---|---|---|
| `Idempotency-Key` | UUID v4 (`9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d`) | `/checkout/start`, `/payments/verify`, `/payments/refund` | Ensures zero double-charging or duplicate order creation. |
| `X-Guest-Token` | `guest_<uuid>` | `/bag/*`, `/checkout/*` | Persists shopping bag and draft state across unauthenticated sessions. |
| `Content-Type` | `application/json` | All `POST`, `PUT`, `PATCH` endpoints | Request payload format. |

### Money Format (Zero Float Standard)
All amounts in request payloads and response bodies are strictly formatted as integers in **paise**:
- ₹12,500 is represented as `1250000`
- ₹45,000 is represented as `4500000`

### Error Response Contract
Every error adheres to the consistent schema:
```json
{
  "code": "STOCK_CONFLICT",
  "message": "This exclusive one-of-one piece was just reserved by another customer.",
  "details": {
    "variant_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "available_qty": 0
  }
}
```

---

## 2. Authentication & Profile Endpoints

### Request OTP
`POST /api/v1/auth/otp/request`
- **Rate Limit:** 3 requests per 10 minutes per phone and per IP
- **Request Body:**
  ```json
  { "phone": "+919840112233" }
  ```
- **Response (200 OK):**
  ```json
  { "status": "sent", "phone": "+919840112233", "expires_in": 300 }
  ```

### Verify OTP
`POST /api/v1/auth/otp/verify`
- Sets `access_token` and `refresh_token` in `httpOnly`, `Secure` cookies.
- Automatically merges guest bag and guest order history to the user.
- **Request Body:**
  ```json
  { "phone": "+919840112233", "otp": "592812" }
  ```
- **Response (200 OK):**
  ```json
  {
    "status": "success",
    "created": false,
    "user": {
      "id": "c1f7b029-...",
      "phone": "+919840112233",
      "full_name": "Meenakshi Sundaram",
      "email": "meenakshi@example.com"
    },
    "access": "jwt.access.token",
    "refresh": "jwt.refresh.token"
  }
  ```

### Customer Profile & DPDP
- `GET /api/v1/me/profile/` — Fetch authenticated customer profile
- `PUT /api/v1/me/profile/` — Update name, email, marketing consent
- `GET /api/v1/me/addresses/` — List saved delivery addresses
- `POST /api/v1/me/addresses/` — Create new delivery address
- `GET /api/v1/me/wishlist/` — List saved saree wishlist items
- `POST /api/v1/me/wishlist/` — Add saree to wishlist
- `POST /api/v1/me/dpdp/export` — Download complete personal data archive
- `POST /api/v1/me/dpdp/erase` — Request permanent data anonymization under DPDP Act

---

## 3. Catalogue & Search Endpoints

### List Products & Facets
`GET /api/v1/products/`
- **Query Parameters:**
  - `collection=<slug>` (e.g. `kanchipuram-heritage`)
  - `fabric=Pure+Mulberry+Silk`
  - `weave=Kanjivaram+Korvai`
  - `zari_type=Pure+Gold+Zari`
  - `occasion=Bridal`
  - `price_min=2000000` (in paise)
  - `price_max=10000000` (in paise)
  - `ordering=-created_at | price_asc | price_desc`
- **Response (200 OK):**
  ```json
  {
    "count": 30,
    "facets": {
      "fabrics": [{"name": "Pure Mulberry Silk", "count": 18}],
      "weaves": [{"name": "Kanjivaram Korvai", "count": 12}],
      "zari_types": [{"name": "Pure Gold Zari", "count": 6}],
      "price_min": 1500000,
      "price_max": 8500000
    },
    "results": [...]
  }
  ```

### Product Detail Page (PDP)
`GET /api/v1/products/{slug}/`
- Returns full saree specifications, weaver cluster, Silk Mark certification, loom batch number, high-res media, and real-time inventory availability.

### Intelligent Search with Synonyms
`GET /api/v1/search?q=Kanchipuram`
- Automatically expands phonetic and regional synonyms: `Kanchipuram` ↔ `Kanjivaram` ↔ `Kanjeevaram`.
- Returns matching products, active collections, and suggested filters.

### Search Suggestions (Autocomplete)
`GET /api/v1/search/suggest?q=Kanj`
- Returns fast prefix matches for sarees, weaves, and motifs.

---

## 4. Shopping Bag (Cart) & Delivery

### Get Shopping Bag
`GET /api/v1/bag`
- Automatically revalidates live status, prices, and stock for every item on read.
- Returns `warnings` array if any item changed price or sold out while in bag.

### Add Saree to Bag
`POST /api/v1/bag/items`
- **Request Body:**
  ```json
  {
    "variant_id": "376cc3d5-3985-4128-8d27-83aa808c9a97",
    "qty": 1,
    "gift_wrap": true,
    "gift_message": "Happy 25th Wedding Anniversary!"
  }
  ```

### Check Delivery & COD Eligibility
`GET /api/v1/delivery/check?pincode=600001`
- **Response (200 OK):**
  ```json
  {
    "pincode": "600001",
    "serviceable": true,
    "courier": "Express Air",
    "estimated_days": 2,
    "cod_eligible": true
  }
  ```

---

## 5. Checkout Critical Path

### Step 1: Start Checkout & Reserve Inventory
`POST /api/v1/checkout/start`
- **Header Required:** `Idempotency-Key: <uuid>`
- Atomically locks inventory row (`select_for_update`) and places 15-minute countdown reservation.
- **Request Body:**
  ```json
  {
    "shipping_address": {
      "name": "Ananya Krishnan",
      "phone": "+919840123456",
      "line1": "Flat 4B, Temple Towers",
      "city": "Chennai",
      "state": "Tamil Nadu",
      "pincode": "600086"
    },
    "utm_source": "instagram_diwali_campaign"
  }
  ```
- **Success (201 Created):**
  ```json
  {
    "order_id": "853e0265-1718-4b0a-bd31-88c797e3825a",
    "order_no": "RUP-2026-000042",
    "status": "draft",
    "subtotal_paise": 4500000,
    "discount_paise": 0,
    "shipping_fee_paise": 0,
    "total_paise": 4500000,
    "reservation_expires_at": "2026-10-30T10:35:00+05:30"
  }
  ```
- **Stock Conflict (409 Conflict):**
  ```json
  {
    "code": "STOCK_CONFLICT",
    "message": "This exclusive one-of-one piece was just reserved by another customer."
  }
  ```

### Step 2: Initialize Payment
`POST /api/v1/checkout/pay`
- **Request Body:**
  ```json
  { "order_id": "853e0265-1718-4b0a-bd31-88c797e3825a" }
  ```
- **Response (200 OK):**
  ```json
  {
    "provider_order_id": "order_Ox123456789",
    "amount": 4500000,
    "currency": "INR",
    "key_id": "rzp_live_xxx"
  }
  ```

### Step 3: Verify Payment Signature
`POST /api/v1/payments/verify`
- Confirms Razorpay signature, captures payment, sets order to Confirmed, converts reserved stock to committed sale, and issues sequential GST Tax Invoice.

---

## 6. Inbound Webhooks

### Razorpay Webhook
`POST /api/v1/webhooks/razorpay/`
- **Header Required:** `X-Razorpay-Signature: <hex_digest>`
- Immediate HTTP 200 acknowledgment with asynchronous Celery task execution.
- Handles `payment.captured`, `order.paid`, and `payment.failed` idempotently.

