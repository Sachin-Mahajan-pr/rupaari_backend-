# RUPAARI Backend Incident Response & Disaster Recovery Plan

> **Brand:** RUPAARI ("Rediscover Yourself")  
> **Scope:** High-availability silk saree e-commerce infrastructure, payment processing, inventory integrity, customer privacy, and Indian DPDP Act compliance.

---

## 1. Incident Severity Matrix

| Severity | Definition | Target Response (SLA) | Target Resolution | Escalation Lead |
|---|---|---|---|---|
| **P0 - Blocker** | Total site outage, double-selling of a one-of-one saree, checkout crash during festival drop, active data breach. | **15 minutes** | **2 hours** | Engineering Lead, CTO, Founder |
| **P1 - Critical** | Payment gateway degraded (>10% drop), logistics webhook failure, Celery task queue lag >10,000 tasks, OTP SMS delivery delay. | **30 minutes** | **4 hours** | Senior Backend Architect |
| **P2 - Major** | Search degraded, Wagtail journal page loading slowly, bulk AWB generation sluggish, analytics delay. | **2 hours** | **12 hours** | On-Call Engineer |
| **P3 - Minor** | Non-critical UI formatting glitch in admin, report export formatting, minor typo. | **Next Business Day** | **3 days** | Assigned Developer |

---

## 2. Emergency Contacts & Escalation Chain

| Role | Title | Primary Contact | Secondary Contact |
|---|---|---|---|
| **Incident Commander** | Lead Backend Architect | `incident-lead@rupaari.com` | +91 98400 11111 |
| **Data Protection Officer (DPO)** | Grievance Officer | `grievance@rupaari.com` | +91 98400 22222 |
| **Infrastructure Lead** | DevOps / Cloud Architect | `devops@rupaari.com` | +91 98400 33333 |
| **Payment Partner Support** | Razorpay Enterprise Desk | Razorpay Priority Hotline | Merchant Portal Ticket |
| **Logistics Lead** | Delhivery / Shiprocket Desk | Logistics Account Manager | Logistics Portal |

---

## 3. Containment Runbooks

### Runbook A: Double-Sell / Stock Contention Anomaly
**Symptom:** Two orders placed for the same one-of-one saree variant.
1. **Immediate Quarantine:** 
   Place one of the duplicate orders on hold in Unfold Admin:
   Change order status to `Payment Status: Under Review`.
2. **Database Stock Audit:**
   Execute emergency stock audit script:
   ```bash
   python manage.py shell -c "from apps.inventory.services import *; print(Inventory.objects.filter(reserved__gt=models.F('on_hand')))"
   ```
3. **Customer Resolution:**
   - The first customer chronologically retains the one-of-one handloom piece.
   - Contact the second customer immediately via personal telephone from Master Weaver Stylist:
     - Offer an exclusive bespoke recreation from the weaver with priority loom scheduling, OR
     - Immediate 100% refund + ₹5,000 goodwill store credit.

### Runbook B: Razorpay Webhook Down or Network Partition
**Symptom:** Customers report payment deducted on UPI/Card, but orders remain in `Pending Payment`.
1. **Do NOT panic or ask customers to pay again.**
2. **Execute Payment Reconciliation Task:**
   Manually trigger payment gateway reconciliation:
   ```bash
   python manage.py shell -c "from apps.payments.tasks import reconcile_payments; print(reconcile_payments())"
   ```
3. This task queries Razorpay APIs for orders placed in the last 24 hours, identifies captured payments with unconfirmed local orders, verifies the signature, transitions orders to `Confirmed`, and dispatches order confirmation WhatsApp messages.

### Runbook C: OTP SMS Flooding or Distributed Brute-Force Attack
**Symptom:** Unusually high spike in `/api/v1/auth/otp/request` calls from specific IP subnets.
1. **Verify Rate Limiter:** The system automatically throttles at 3 requests per 10 minutes per phone and per IP.
2. **Enforce WAF Block:**
   If attack continues across rotating IPs:
   In AWS WAF / CloudFront, enable IP rate limiting rule:
   `Limit requests to /api/v1/auth/otp/* to 20 requests per IP per 5 minutes`.
3. Check `otp_lockout:*` keys in Redis to ensure affected customer numbers are safeguarded.

---

## 4. Indian DPDP Act Mandatory Breach Protocol

Under the **Digital Personal Data Protection Act, 2023 (DPDP)**, RUPAARI operates as a Data Fiduciary. Any incident involving unauthorized access, exposure, or leakage of customer personal data (phone numbers, addresses, purchase history) must strictly comply with statutory obligations:

```mermaid
flowchart TD
    Detect["Data Breach Detected (T=0h)"] --> Contain["Containment & Isolation of Compromised Systems (T < 2h)"]
    Contain --> Assess["Assess Scope, Compromised Entities & Severity (T < 12h)"]
    Assess --> ReportDPBI["Notify Data Protection Board of India (DPBI) (Within 72 Hours)"]
    Assess --> NotifyUsers["Send Clear, Direct Notification to Affected Customers"]
    ReportDPBI --> Remediate["Implement Long-Term Vulnerability Remediation"]
    NotifyUsers --> Remediate
    Remediate --> PIR["Publish Post-Incident Review & File Compliance Report"]
```

### Mandatory Notification Requirements (Within 72 Hours)
1. **Notice to Data Protection Board of India (DPBI):**
   - Nature and extent of personal data compromised
   - Estimated number of affected data principals (customers)
   - Immediate containment actions taken
   - Contact details of RUPAARI Grievance Officer (`grievance@rupaari.com`)
2. **Notice to Affected Customers:**
   - Delivered via SMS, WhatsApp, and registered Email.
   - Plain-language description of data affected.
   - Recommended customer safeguards (e.g. review active login sessions at `/api/v1/auth/sessions`).

---

## 5. Post-Incident Review (PIR) Template

Every P0 or P1 incident mandates a formal Post-Incident Review within 3 business days:
1. **Summary & Timeline:** Timestamped log of events from detection to restoration.
2. **Root Cause Analysis (5 Whys):** The fundamental technical or operational flaw that permitted the incident.
3. **Business Impact:** Downtime duration, orders affected, financial exposure, customer satisfaction score impact.
4. **Action Items (Preventative):** Concrete Jira/Linear engineering tasks with assigned owners and due dates to guarantee the incident cannot recur.

