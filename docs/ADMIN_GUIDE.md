# RUPAARI Staff & Brand Administration Guide

> **Brand:** RUPAARI ("Rediscover Yourself")  
> **Admin Portal:** `https://api.rupaari.com/admin/` (or `http://localhost:8000/admin/` in development)  
> **Theme:** Custom Django Unfold in Imperial Maroon (`#5A1520`), Deep Maroon (`#3B0D14`), Antique Gold (`#B08A4E`), and Cream (`#F6EEE2`).

---

## 1. Staff Roles & Permission Hierarchy

RUPAARI enforces strict role-based access control (RBAC). Every staff member is assigned to one or more predefined groups:

| Role Name | Access Scope | Key Permissions |
|---|---|---|
| **Owner** | Full System Superuser | Full access to all apps, Global Site Settings, DPDP erasure, financial reconciliations, staff account creation. |
| **Catalogue Manager** | Catalog & Content | Create and publish products, collections, media uploads, manage Wagtail CMS journal and craft stories. |
| **Operations** | Fulfilment & Shipping | Order status progression (Confirmed → Packed → Shipped), bulk AWB generation, manifest printing, courier pickup coordination. |
| **Support** | Customer Care & Returns | Address updates, order lookup, return inspection recording, customer communications, refund/credit approval. |
| **Finance** | Accounting & Invoicing | Access to GST tax invoices, GSTR-1 monthly sales summaries, COD remittance reconciliation, gateway payout audits. |
| **Marketing** | Promotions & CRM | Coupon creation, automatic discount rules, newsletter subscriber exports, consultation bookings. |
| **Boutique Consultant** | Consultations & VIP Sales | Booking video styling sessions, manual order creation for WhatsApp boutique sales. |

---

## 2. Product Management & Publishing Workflow

### The "Publish Validation Rule"
To maintain RUPAARI's luxury brand positioning, the system strictly blocks any product from being marked **Live** unless it satisfies every one of the following criteria:
1. **Title & Short Line:** Non-empty, evocative title (e.g. *Imperial Peacock Kanjivaram Korvai Silk Saree*).
2. **Pricing:** Valid MRP and selling price in paise set on the variant.
3. **Weight:** Accurate weight in grams (e.g. 850g) for shipping computation.
4. **Photos:** **Minimum of 4 high-resolution media items**.
5. **Alt Text:** **Every attached photo MUST have descriptive alt text** (e.g. *Close-up of Mayil (peacock) motif in pure gold zari along the Kanchipuram border*). Accessibility is strictly enforced.
6. **Stock:** At least 1 unit of stock recorded in warehouse inventory.

### South Indian Saree Heritage Attributes
When listing sarees, always complete the regional craft specifications:
- **Weave:** *Kanjivaram Korvai, Uppada Jamdani, Mysore Crepe, Gadwal Sico, Pochampally Ikat, Kerala Kasavu, Chettinad Handloom*.
- **Zari Type:** *Pure Gold Zari (Tested Zari Certificate attached), Half Fine Zari, Imitation Metallic Zari*.
- **Authenticity Certifications:** Check the appropriate badges:
  - `Silk Mark Certified`
  - `Handloom Mark Certified`
  - `Geographical Indication (GI) Tagged`
- **Weaver Cluster & Loom Batch:** Document the weaver village (e.g. *Sirumugai Cluster, Weaver Batch #42*) for provenance tracking.

### Admin Actions
- **Duplicate Saree:** In the Product list view, select a saree and choose *Duplicate selected products*. This clones all attributes, fabric details, and care instructions to a new `Draft` saree, saving time on similar weaves.
- **Bulk Import/Export:** Use the *Import / Export* buttons in the top-right corner to upload CSV/Excel batches of new saree collections.

---

## 3. Inventory Control & The "One-of-One" Rule

### Understanding One-of-One Stock
Because master weavers rarely produce two identical handloom pieces, many sarees in the vault have `on_hand = 1`. 
- When an online customer begins checkout, the piece is **reserved for 15 minutes**.
- During this window, `reserved = 1`, and `available_qty = 0`. Other shoppers will see the piece marked as *In another customer's cart*.
- If the customer abandons checkout, Celery automatically releases the reservation.

### Recording In-Store / WhatsApp VIP Sales
If a customer walks into the boutique or purchases a one-of-one saree directly over WhatsApp:
1. Go to **Inventory → Inventories** in the admin.
2. Select the variant.
3. Click the action: **Mark as Sold Offline (Boutique / WhatsApp)**.
4. Enter the quantity (1) and customer reference note.
5. **Why this matters:** This instantly decrements on-hand stock and writes an append-only ledger entry, preventing a web shopper from purchasing an already-sold piece.

### Manual Inventory Adjustments
Any stock modification (e.g. damaged during handling, annual stock take) requires an explicit reason in the prompt:
`Adjust Stock -> Enter new count -> Enter Reason: "Damaged during photo shoot / Thread pull"`

---

## 4. Order Fulfilment & Packaging

### Order Progression Stages
1. **Confirmed:** Payment received or COD verified. Ready for picking.
2. **Packed:** Staff retrieves saree from vault, validates Silk Mark tag, wraps in acid-free tissue paper inside RUPAARI maroon-and-gold rigid keepsake box.
   - Scan or verify variant barcode.
   - Click **Mark Packed** in admin.
3. **Shipped:** Courier pickup completed.
   - Select orders in admin → **Generate Shipping Labels / Manifest**.
   - The system automatically communicates with Shiprocket/Delhivery, assigns an AWB number, attaches insurance for sarees valued over ₹25,000, and triggers an automated WhatsApp message to the customer with live tracking.

### Creating Manual Orders for WhatsApp Sales
For high-value bridal clients ordering through personal consultation:
1. Navigate to **Orders → Create Manual Order**.
2. Enter the customer's phone number and delivery address.
3. Select the saree variants.
4. Select payment method (*Bank Transfer / UPI / In-Store Card*).
5. The system automatically computes GST, commits inventory, sets order to Confirmed, and generates a GST tax invoice PDF.

---

## 5. Returns, Inspections & Store Credit

### Return Policy Rules
- **Return Window:** 7 days from the confirmed delivery date.
- **Exclusions:** Customized sarees (e.g. with unstitched blouse piece already cut/stitched) and Made-to-Order bridal commissions cannot be returned.

### Receiving & Inspecting a Return
1. Once reverse courier arrives at vault, open **Returns → Return Requests**.
2. Change status to `Received at Vault`.
3. Conduct 4-point inspection:
   - Saree unblemished, free of perfume/stains
   - Zari intact without pulls
   - Original Silk Mark / Handloom Mark tags still attached
   - Original RUPAARI box and cloth bag included
4. Select inspection result: `Passed` or `Failed (Damaged)`.
5. If passed, choose resolution:
   - **Store Credit (+5% Retention Bonus):** Highly recommended. Issues digital store credit for the full purchase price + 5% extra brand bonus (e.g. ₹40,000 saree yields ₹42,000 store credit).
   - **Original Payment Gateway Refund:** Refunds back to the customer's original card/UPI account via Razorpay.

---

## 6. Financial Reporting & GST

- **GST Invoices:** Automatically generated for every confirmed order with sequential numbering per financial year (e.g. `RUP/2026-27/0042`).
- **Download Invoices:** Click *Download GST Invoice (PDF)* on any order screen.
- **Monthly GSTR-1 Summaries:** Under **Reports → GST Monthly Summary**, select the tax period (e.g. October 2026) to view total taxable value, intra-state CGST (2.5% / 6%), SGST (2.5% / 6%), and inter-state IGST (5% / 12%).

