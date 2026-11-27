"""Locust Load Test Suite for RUPAARI South Indian Silk Saree E-Commerce.

Simulates high-velocity festival drop traffic:
- 100+ concurrent shoppers browsing collections, product pages, and facets
- Searching saree weaves and GI clusters
- Adding one-of-one sarees to shopping bag
- High-concurrency checkout race on limited inventory (verifying 201 Created vs 409 Stock Conflict)
"""

import uuid

from locust import HttpUser, between, tag, task


class SareeShopperUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Initialize guest session with a unique guest token."""
        self.guest_token = f"guest_drop_{uuid.uuid4().hex[:12]}"
        self.headers = {
            "X-Guest-Token": self.guest_token,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        self.active_variant_id = None
        self.product_slug = None

    @task(4)
    @tag("browse")
    def browse_catalogue(self):
        """Browses catalog list with filters and facets."""
        with self.client.get(
            "/api/v1/products/?fabric=Pure+Mulberry+Silk",
            headers=self.headers,
            name="/products?fabric=Pure+Mulberry+Silk",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                if results:
                    selected = results[0]
                    self.product_slug = selected.get("slug")
                    variants = selected.get("variants", [])
                    if variants:
                        self.active_variant_id = str(variants[0].get("id"))
                resp.success()
            else:
                resp.failure(f"Failed to fetch catalog: {resp.status_code}")

    @task(3)
    @tag("search")
    def search_synonyms(self):
        """Simulates full-text search with saree synonym expansion."""
        queries = ["Kanchipuram", "Kanjivaram", "Brocade", "Temple Border", "Kasavu"]
        import random

        q = random.choice(queries)
        with self.client.get(
            f"/api/v1/search?q={q}",
            headers=self.headers,
            name="/search?q=[query]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Search query failed: {resp.status_code}")

    @task(3)
    @tag("pdp")
    def view_product_detail(self):
        """Views rich product details and heritage story."""
        slug = self.product_slug or "royal-kanjivaram-brocade"
        with self.client.get(
            f"/api/v1/products/{slug}/",
            headers=self.headers,
            name="/products/[slug]/",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            elif resp.status_code == 404:
                resp.success()  # Non-existent slug during dynamic drop
            else:
                resp.failure(f"PDP failed: {resp.status_code}")

    @task(2)
    @tag("delivery")
    def check_pincode_serviceability(self):
        """Checks delivery timeline and COD eligibility."""
        pincodes = ["600001", "560001", "500001", "400001", "110001"]
        import random

        pin = random.choice(pincodes)
        with self.client.get(
            f"/api/v1/delivery/check?pincode={pin}",
            headers=self.headers,
            name="/delivery/check?pincode=[pin]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Delivery check failed: {resp.status_code}")

    @task(2)
    @tag("bag")
    def manage_bag(self):
        """Adds saree to bag and inspects bag totals."""
        if not self.active_variant_id:
            return

        payload = {
            "variant_id": self.active_variant_id,
            "qty": 1,
            "gift_wrap": False,
        }
        with self.client.post(
            "/api/v1/bag/items",
            json=payload,
            headers=self.headers,
            name="/bag/items",
            catch_response=True,
        ) as resp:
            if resp.status_code in (200, 201):
                resp.success()
            elif resp.status_code == 409:
                resp.success()  # Saree already reserved / out of stock is valid business logic
            else:
                resp.failure(f"Add to bag failed: {resp.status_code} - {resp.text}")

        # View bag
        self.client.get("/api/v1/bag", headers=self.headers, name="/bag")

    @task(1)
    @tag("checkout_race")
    def race_for_checkout(self):
        """High-concurrency checkout race.

        Requires Idempotency-Key.
        Expects HTTP 201 for the winning buyer, or HTTP 409 for competing buyers.
        """
        if not self.active_variant_id:
            return

        idem_key = f"idem_{self.guest_token}_{uuid.uuid4().hex[:8]}"
        headers = dict(self.headers)
        headers["Idempotency-Key"] = idem_key

        payload = {
            "shipping_address": {
                "name": "Drop Shopper",
                "phone": "+919840199999",
                "line1": "10 Festival Lane",
                "city": "Chennai",
                "state": "Tamil Nadu",
                "pincode": "600001",
            },
            "utm_source": "locust_load_test",
        }

        with self.client.post(
            "/api/v1/checkout/start",
            json=payload,
            headers=headers,
            name="/checkout/start",
            catch_response=True,
        ) as resp:
            if resp.status_code == 201:
                # Successfully secured the saree reservation
                resp.success()
            elif resp.status_code == 409:
                # Expected stock conflict when saree was claimed by a faster buyer
                resp.success()
            elif resp.status_code == 400 and "empty" in resp.text.lower():
                # Bag was empty because piece was already claimed
                resp.success()
            else:
                resp.failure(f"Unexpected checkout failure: {resp.status_code} - {resp.text}")
