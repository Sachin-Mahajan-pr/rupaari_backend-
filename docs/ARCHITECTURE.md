# RUPAARI System Architecture & Technical Specifications

> **Tagline:** Rediscover Yourself  
> **Domain:** Luxury South Indian Handloom Silk Saree E-Commerce  
> **Pattern:** Modular Monolith with Thin Views, Pure Services, and Strict Transaction Boundaries

---

## 1. High-Level System Architecture

RUPAARI is structured as a modular monolith in Python 3.12 / Django 5.2 LTS, designed to scale to massive festival drops (e.g. Diwali, Pongal, Varalakshmi Vratham, Akshaya Tritiya) while ensuring zero inventory overselling.

```mermaid
graph TD
    Client["Client (Web / Mobile PWA)"] --> |HTTPS / TLS 1.3| CloudFront["CloudFront CDN (Media & Cache)"]
    Client --> |API Requests| ALB["AWS Application Load Balancer"]
    
    subgraph VPC["AWS VPC (ap-south-1 Mumbai)"]
        ALB --> |HTTP / Health Check| ECS["ECS Fargate: Django Gunicorn API Tasks"]
        
        subgraph AppTier["Application Tier"]
            ECS --> |Task Dispatch| RedisBroker["ElastiCache Redis: Celery Broker & Caching"]
            CeleryWorkers["ECS Fargate: Celery Async Workers & Beat"] --> RedisBroker
        end
        
        subgraph DataTier["Data Persistence Tier"]
            ECS --> |psycopg3 / Atomic Row Locks| RDS["RDS PostgreSQL 16 Multi-AZ (Active/Standby)"]
            CeleryWorkers --> |Read / Write| RDS
            ECS --> |Direct Read / Write| RedisBroker
        end
    end
    
    subgraph Storage["Object Storage"]
        ECS --> |Direct Signed Uploads| S3["AWS S3 Media & Invoices Bucket"]
        CloudFront --> |Origin Access Control| S3
    end
    
    subgraph ExternalGateways["External Enterprise Gateways"]
        CeleryWorkers --> |Payment Handshake| Razorpay["Razorpay Payment Gateway"]
        CeleryWorkers --> |Reverse / Forward Logistics| Courier["Logistics (Shiprocket / Delhivery)"]
        CeleryWorkers --> |Transactional Alerts| Comms["WhatsApp / SMS / SendGrid"]
    end
```

---

## 2. Order State Machine & Transition Rules

All order transitions are strictly managed in a single transition table inside `apps/orders/services.py:ORDER_TRANSITIONS`. Any illegal transition raises an explicit `OrderStateTransitionError`.

```mermaid
stateDiagram-v2
    [*] --> Draft : User initiates checkout
    Draft --> PendingPayment : Address verified & payment initialized
    Draft --> Expired : 15-min countdown elapsed without payment
    
    PendingPayment --> Confirmed : Verified payment signature / webhook
    PendingPayment --> PaymentFailed : Gateway decline / card rejected
    PendingPayment --> Expired : Reservation TTL expires
    
    PaymentFailed --> [*] : Release stock
    Expired --> [*] : Release stock
    
    Confirmed --> Packed : Warehouse barcode scan & packaging
    Confirmed --> Cancelled : Customer or boutique cancellation
    
    Packed --> Shipped : Courier pickup & AWB generation
    Packed --> Cancelled : Staff emergency cancellation
    
    Shipped --> OutForDelivery : Arrival at local destination hub
    Shipped --> DeliveryFailed : Customer unreachable / address issue
    Shipped --> RTO : Return to Origin initiated
    
    OutForDelivery --> Delivered : Customer OTP / signature delivery
    OutForDelivery --> DeliveryFailed : Unsuccessful delivery attempt
    
    DeliveryFailed --> OutForDelivery : Next-day re-attempt (max 3)
    DeliveryFailed --> RTO : Unresolved after 3 attempts
    
    Delivered --> ReturnRequested : Return lodged within 7-day window
    Delivered --> Closed : 7-day return window elapses
    
    ReturnRequested --> ReturnApproved : Staff approves reverse pickup
    ReturnRequested --> ReturnRejected : Exceeds policy / Made-to-order
    
    ReturnApproved --> [*] : Reverse pickup & inspection
    Closed --> [*] : Terminal complete
    Cancelled --> [*] : Terminal refunded
    RTO --> [*] : Restocked upon return arrival
```

---

## 3. Checkout Critical Path (The "One-of-One" Race)

For limited-edition sarees where `on_hand = 1`, multiple concurrent shoppers must never be permitted to checkout simultaneously.

```mermaid
sequenceDiagram
    autonumber
    actor Shopper as Customer / Browser
    participant API as Checkout API (/checkout/start)
    participant Idem as Idempotency Mixin
    participant Cart as Bag Revalidation Service
    participant Inv as Inventory Service
    participant DB as PostgreSQL (select_for_update)
    participant RZP as Razorpay Gateway

    Shopper->>API: POST /api/v1/checkout/start [Idempotency-Key: UUID]
    API->>Idem: Check IdempotencyKey(key, hash)
    alt Replay Request with Same Hash
        Idem-->>Shopper: Return Cached Response (HTTP 201)
    end

    API->>Cart: Revalidate Bag (Live status, Prices, Real-time Stock)
    API->>Inv: reserve_stock(variant_id, qty=1)
    
    critical Atomic Database Transaction
        Inv->>DB: SELECT * FROM inventory WHERE variant_id=X FOR UPDATE
        DB-->>Inv: Row locked (exclusive row lock)
        Note over Inv,DB: Check: on_hand - reserved >= requested_qty
        alt Available Stock >= Qty
            Inv->>DB: UPDATE inventory SET reserved = reserved + qty
            Inv->>DB: INSERT INTO stock_movement (type='reserve', qty=1)
            DB-->>Inv: Lock released on commit
        else Insufficient Stock (Piece already reserved/sold)
            Inv-->>API: Raise StockConflictError
            API-->>Shopper: HTTP 409 Conflict ("This piece was just reserved by another shopper")
        end
    end

    API->>RZP: Create Order (amount_paise, receipt=RUP-YYYY-NNNNNN)
    RZP-->>API: Returns provider_order_id (order_xxx)
    API-->>Shopper: HTTP 201 Created (order_no, provider_order_id, countdown=15m)
```

---

## 4. Payment Verification & Webhook Handling

To defend against client manipulation, payments are never confirmed via frontend responses.

```mermaid
sequenceDiagram
    autonumber
    actor Shopper as Customer Browser
    participant RZP_Modal as Razorpay Checkout Modal
    participant RZP_Servers as Razorpay Core Servers
    participant WebhookAPI as /api/v1/webhooks/razorpay/
    participant Celery as Celery Payment Worker
    participant PaymentSvc as Payment Service
    participant OrderSvc as Order State Machine

    Shopper->>RZP_Modal: Submits UPI / Netbanking / Card
    RZP_Modal->>RZP_Servers: Processes payment transaction
    RZP_Servers-->>Shopper: Displays "Payment Successful"
    
    par Async Server-to-Server Notification
        RZP_Servers->>WebhookAPI: POST Webhook (X-Razorpay-Signature)
        WebhookAPI->>WebhookAPI: Fast HMAC-SHA256 signature check
        WebhookAPI-->>RZP_Servers: HTTP 200 OK (immediate ack < 50ms)
        WebhookAPI->>Celery: Enqueue process_razorpay_webhook_payload
        Celery->>PaymentSvc: Idempotent capture on provider_payment_id
        PaymentSvc->>OrderSvc: Transition order to Confirmed
        OrderSvc->>OrderSvc: Commit reserved stock to sold
        OrderSvc->>OrderSvc: Issue GST Tax Invoice (RUP/YYYY-YY/NNNN)
        OrderSvc->>OrderSvc: Queue WhatsApp & Email notification
    and Client Return (Optional Fast-Path)
        Shopper->>PaymentSvc: POST /api/v1/payments/verify
        PaymentSvc->>PaymentSvc: Verify signature & amount
        PaymentSvc-->>Shopper: Confirmed order details
    end
```

---

## 5. Security & DPDP Compliance

- **Authentication:** `djangorestframework-simplejwt` issuing short-lived access tokens (15 mins) and rotating refresh tokens (7 days) stored exclusively in `httpOnly`, `Secure`, `SameSite=Lax` cookies.
- **Brute-Force Lockout:** `django-axes` tracking failed login attempts with progressive IP and phone cooldowns.
- **OTP Protection:** 6-digit OTPs are hashed using SHA-256 with a secret server-side pepper (`OTP_PEPPER`) before Redis storage; rate-limited to 3 requests per 10 minutes per phone and per IP.
- **DPDP Act (Digital Personal Data Protection):**
  - Customer data export endpoint: `/api/v1/me/dpdp/export`
  - Customer data erasure request endpoint: `/api/v1/me/dpdp/erase`
  - Immutable consent ledger: `ConsentRecord` tracking timestamp, IP, and policy version.

