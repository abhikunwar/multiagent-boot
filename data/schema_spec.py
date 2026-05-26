"""
RetailSense Bootcamp — Data Schema Specification
=================================================
This file is given TO the candidate as a starting point.
It defines:
  - The schema (columns + types) for each dataset
  - Business constraints the generated data must satisfy
  - 3 seed rows per dataset as examples
  - A DataValidator class to check their generated data

The candidate's job (Exercise 0) is to implement generate_all_data()
using these specs and produce realistic, constraint-satisfying datasets.
"""

from dataclasses import dataclass
from typing import Any
import random
import json
from datetime import date, timedelta

# ─────────────────────────────────────────────────────────────────────────────
# SCHEMA DEFINITIONS
# Each schema tells the candidate: column name, data type, allowed values/range
# ─────────────────────────────────────────────────────────────────────────────

CUSTOMER_SCHEMA = {
    "description": "One row per customer. Represents the user base of an online retail store.",
    "columns": {
        "customer_id":      {"type": "string",  "format": "CUS_XXXX (4-digit zero-padded)"},
        "age":              {"type": "int",      "range": [18, 70]},
        "gender":           {"type": "category", "values": ["M", "F", "Other"]},
        "city_tier":        {"type": "category", "values": ["Tier1", "Tier2", "Tier3"],
                             "note": "Tier1=metro, Tier2=large city, Tier3=small town"},
        "loyalty_segment":  {"type": "category", "values": ["Bronze", "Silver", "Gold", "Platinum"]},
        "account_age_days": {"type": "int",      "range": [30, 1825]},
        "preferred_category":{"type": "category","values": ["Electronics","Apparel","Home","Beauty","Sports"]},
        "email_opt_in":     {"type": "bool",     "values": [True, False]},
    },
    "constraints": [
        "Platinum customers must have account_age_days >= 365",
        "Platinum + Gold customers should be ~20% of total (realistic loyalty distribution)",
        "City tier distribution: Tier1 ~30%, Tier2 ~45%, Tier3 ~25%",
        "Age distribution should be roughly bell-shaped around 32-38",
    ],
    "seed_rows": [
        {"customer_id": "CUS_0001", "age": 28, "gender": "F", "city_tier": "Tier1",
         "loyalty_segment": "Silver", "account_age_days": 420, "preferred_category": "Beauty", "email_opt_in": True},
        {"customer_id": "CUS_0002", "age": 45, "gender": "M", "city_tier": "Tier2",
         "loyalty_segment": "Gold", "account_age_days": 900, "preferred_category": "Electronics", "email_opt_in": False},
        {"customer_id": "CUS_0003", "age": 33, "gender": "F", "city_tier": "Tier3",
         "loyalty_segment": "Bronze", "account_age_days": 95, "preferred_category": "Apparel", "email_opt_in": True},
    ]
}

PRODUCT_SCHEMA = {
    "description": "Product catalogue. Each row is a SKU available on the platform.",
    "columns": {
        "product_id":    {"type": "string",  "format": "PRD_XXXX (4-digit zero-padded)"},
        "category":      {"type": "category","values": ["Electronics","Apparel","Home","Beauty","Sports"]},
        "sub_category":  {"type": "string",  "note": "e.g. Smartphones, T-Shirts, Cookware, Serum, Running Shoes"},
        "brand_tier":    {"type": "category","values": ["Budget","Mid","Premium"]},
        "base_price":    {"type": "float",   "range": [99, 49999],
                          "note": "INR. Electronics skew higher, Apparel/Beauty skew lower"},
        "discount_pct":  {"type": "float",   "range": [0, 60],
                          "note": "% discount off base_price. Budget brands discount more"},
        "stock_units":   {"type": "int",     "range": [0, 500]},
        "rating":        {"type": "float",   "range": [1.0, 5.0], "note": "avg customer rating"},
        "is_active":     {"type": "bool",    "values": [True, False]},
    },
    "constraints": [
        "Premium brand_tier products must have base_price >= 2000",
        "Budget brand_tier products must have discount_pct >= 10",
        "stock_units = 0 should set is_active = False",
        "Electronics base_price should be significantly higher on average than Apparel",
        "rating should be normally distributed around 3.8 with std ~0.6",
    ],
    "seed_rows": [
        {"product_id": "PRD_0001", "category": "Electronics", "sub_category": "Smartphones",
         "brand_tier": "Premium", "base_price": 79999, "discount_pct": 5.0, "stock_units": 45, "rating": 4.5, "is_active": True},
        {"product_id": "PRD_0002", "category": "Apparel", "sub_category": "T-Shirts",
         "brand_tier": "Budget", "base_price": 299, "discount_pct": 30.0, "stock_units": 200, "rating": 3.6, "is_active": True},
        {"product_id": "PRD_0003", "category": "Beauty", "sub_category": "Serum",
         "brand_tier": "Mid", "base_price": 1299, "discount_pct": 15.0, "stock_units": 0, "rating": 4.1, "is_active": False},
    ]
}

ORDER_SCHEMA = {
    "description": "Transaction log. Each row is one order (one product per order for simplicity).",
    "columns": {
        "order_id":       {"type": "string",  "format": "ORD_XXXXXX (6-digit zero-padded)"},
        "customer_id":    {"type": "string",  "note": "Foreign key → CUSTOMER_SCHEMA"},
        "product_id":     {"type": "string",  "note": "Foreign key → PRODUCT_SCHEMA"},
        "order_date":     {"type": "date",    "range": ["2023-06-01", "2024-05-31"],
                           "note": "Last 12 months of orders"},
        "quantity":       {"type": "int",     "range": [1, 5]},
        "final_price":    {"type": "float",
                           "formula": "base_price * (1 - discount_pct/100) * quantity"},
        "payment_method": {"type": "category","values": ["UPI", "Card", "COD", "Wallet"]},
        "delivery_days":  {"type": "int",     "range": [1, 10],
                           "note": "Tier1 cities should skew lower (1-3 days)"},
        "returned":       {"type": "bool",    "values": [True, False],
                           "note": "~8% return rate overall; Electronics returns ~12%"},
        "review_score":   {"type": "float",   "range": [1, 5],
                           "note": "nullable — only ~40% of orders get a review"},
    },
    "constraints": [
        "customer_id must exist in the customers dataset",
        "product_id must exist in the products dataset and is_active must be True",
        "Platinum customers should have 2x average order frequency vs Bronze",
        "final_price must equal base_price * (1 - discount_pct/100) * quantity",
        "UPI payment should be most common (~40%), COD least common (~10%)",
        "Gold/Platinum customers prefer Card payments more than Bronze/Silver",
        "Seasonal spike: orders in Oct-Nov should be 1.5x monthly average (festive season)",
    ],
    "seed_rows": [
        {"order_id": "ORD_000001", "customer_id": "CUS_0001", "product_id": "PRD_0002",
         "order_date": "2024-01-15", "quantity": 2, "final_price": 417.8,
         "payment_method": "UPI", "delivery_days": 2, "returned": False, "review_score": 4.0},
        {"order_id": "ORD_000002", "customer_id": "CUS_0002", "product_id": "PRD_0001",
         "order_date": "2023-11-05", "quantity": 1, "final_price": 75999.05,
         "payment_method": "Card", "delivery_days": 1, "returned": False, "review_score": None},
        {"order_id": "ORD_000003", "customer_id": "CUS_0003", "product_id": "PRD_0002",
         "order_date": "2023-08-20", "quantity": 1, "final_price": 209.3,
         "payment_method": "COD", "delivery_days": 7, "returned": True, "review_score": 2.0},
    ]
}

ALL_SCHEMAS = {
    "customers": CUSTOMER_SCHEMA,
    "products":  PRODUCT_SCHEMA,
    "orders":    ORDER_SCHEMA,
}

# ─────────────────────────────────────────────────────────────────────────────
# VALIDATOR — candidates run this to check their generated data
# ─────────────────────────────────────────────────────────────────────────────

class DataValidator:
    """
    Run this against your generated data to check constraint satisfaction.
    All checks print PASS / FAIL with details.

    Usage:
        from data.schema_spec import DataValidator
        validator = DataValidator(customers, products, orders)
        validator.run_all()
    """

    def __init__(self, customers: list[dict], products: list[dict], orders: list[dict]):
        self.customers = customers
        self.products  = products
        self.orders    = orders
        self.passes    = 0
        self.fails     = 0

    def check(self, name: str, condition: bool, detail: str = ""):
        if condition:
            print(f"  ✅ PASS  {name}")
            self.passes += 1
        else:
            print(f"  ❌ FAIL  {name}" + (f" — {detail}" if detail else ""))
            self.fails += 1

    def run_all(self):
        print("\n" + "═"*55)
        print("  RetailSense Data Validator")
        print("═"*55)

        self._check_customers()
        self._check_products()
        self._check_orders()
        self._check_referential_integrity()

        print("─"*55)
        print(f"  Result: {self.passes} passed, {self.fails} failed")
        print("═"*55 + "\n")

    def _check_customers(self):
        print("\n[Customers]")
        c = self.customers
        self.check("Non-empty", len(c) >= 50, f"only {len(c)} rows")
        self.check("Has required columns",
            all(k in c[0] for k in CUSTOMER_SCHEMA["columns"]))
        ages = [r["age"] for r in c]
        self.check("Age in range [18,70]", all(18 <= a <= 70 for a in ages))

        platinum = [r for r in c if r["loyalty_segment"] == "Platinum"]
        bad_plat  = [r for r in platinum if r["account_age_days"] < 365]
        self.check("Platinum ≥ 365 account days",
            len(bad_plat) == 0, f"{len(bad_plat)} violations")

        top_pct = len([r for r in c if r["loyalty_segment"] in ("Gold","Platinum")]) / len(c)
        self.check("Gold+Platinum ~15-25% of base",
            0.10 <= top_pct <= 0.35, f"got {top_pct:.1%}")

        tier1_pct = len([r for r in c if r["city_tier"] == "Tier1"]) / len(c)
        self.check("Tier1 cities 20-40%",
            0.20 <= tier1_pct <= 0.40, f"got {tier1_pct:.1%}")

    def _check_products(self):
        print("\n[Products]")
        p = self.products
        self.check("Non-empty", len(p) >= 20, f"only {len(p)} rows")

        premium_cheap = [r for r in p if r["brand_tier"] == "Premium" and r["base_price"] < 2000]
        self.check("Premium price ≥ 2000",
            len(premium_cheap) == 0, f"{len(premium_cheap)} violations")

        budget_nodiscount = [r for r in p if r["brand_tier"] == "Budget" and r["discount_pct"] < 10]
        self.check("Budget discount ≥ 10%",
            len(budget_nodiscount) == 0, f"{len(budget_nodiscount)} violations")

        oosactive = [r for r in p if r["stock_units"] == 0 and r["is_active"]]
        self.check("Out-of-stock → inactive",
            len(oosactive) == 0, f"{len(oosactive)} violations")

        elec_avg = sum(r["base_price"] for r in p if r["category"] == "Electronics") / \
                   max(1, len([r for r in p if r["category"] == "Electronics"]))
        app_avg  = sum(r["base_price"] for r in p if r["category"] == "Apparel") / \
                   max(1, len([r for r in p if r["category"] == "Apparel"]))
        self.check("Electronics avg price > Apparel avg price",
            elec_avg > app_avg, f"Electronics={elec_avg:.0f}, Apparel={app_avg:.0f}")

    def _check_orders(self):
        print("\n[Orders]")
        o = self.orders
        self.check("Non-empty", len(o) >= 100, f"only {len(o)} rows")

        price_ok = []
        prod_map = {r["product_id"]: r for r in self.products}
        for row in o:
            prod = prod_map.get(row["product_id"])
            if prod:
                expected = round(prod["base_price"] * (1 - prod["discount_pct"]/100) * row["quantity"], 2)
                price_ok.append(abs(row["final_price"] - expected) < 1.0)
        if price_ok:
            self.check("final_price formula correct",
                all(price_ok), f"{price_ok.count(False)} wrong")

        ret_rate = sum(1 for r in o if r["returned"]) / len(o)
        self.check("Return rate 5-15%",
            0.05 <= ret_rate <= 0.15, f"got {ret_rate:.1%}")

        upi_pct = sum(1 for r in o if r["payment_method"] == "UPI") / len(o)
        self.check("UPI most common (>30%)", upi_pct > 0.30, f"got {upi_pct:.1%}")

        oct_nov = [r for r in o if str(r["order_date"])[5:7] in ("10","11")]
        other   = [r for r in o if str(r["order_date"])[5:7] not in ("10","11")]
        if other:
            monthly_other = len(other) / 10
            monthly_festive = len(oct_nov) / 2
            self.check("Festive season spike (Oct-Nov 1.3x+)",
                monthly_festive >= monthly_other * 1.2,
                f"festive/mo={monthly_festive:.0f}, other/mo={monthly_other:.0f}")

    def _check_referential_integrity(self):
        print("\n[Referential Integrity]")
        cust_ids = {r["customer_id"] for r in self.customers}
        prod_ids = {r["product_id"] for r in self.products if r["is_active"]}

        bad_cust = [r for r in self.orders if r["customer_id"] not in cust_ids]
        self.check("All order.customer_id exists",
            len(bad_cust) == 0, f"{len(bad_cust)} orphaned orders")

        bad_prod = [r for r in self.orders if r["product_id"] not in prod_ids]
        self.check("All order.product_id is active product",
            len(bad_prod) == 0, f"{len(bad_prod)} orders on inactive products")


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE TASK — implement this function
# ─────────────────────────────────────────────────────────────────────────────

def generate_all_data(
    n_customers: int = 200,
    n_products:  int = 50,
    n_orders:    int = 800,
    seed: int = 42,
) -> tuple[list[dict], list[dict], list[dict]]:
    """
    ╔══════════════════════════════════════════════════════════╗
    ║  CANDIDATE EXERCISE 0 — Implement this function          ║
    ╠══════════════════════════════════════════════════════════╣
    ║  Generate three datasets that satisfy ALL constraints    ║
    ║  defined in CUSTOMER_SCHEMA, PRODUCT_SCHEMA, ORDER_SCHEMA║
    ║                                                          ║
    ║  Requirements:                                           ║
    ║  1. Use random with the provided seed for reproducibility║
    ║  2. All DataValidator checks must PASS                   ║
    ║  3. Data must feel realistic (not uniform distributions) ║
    ║  4. Use Python stdlib only — no pandas/faker needed      ║
    ║                                                          ║
    ║  Hints:                                                  ║
    ║  - Use random.choices() with weights for distributions   ║
    ║  - Build customers first, then products, then orders     ║
    ║  - For orders, sample from active products only          ║
    ║  - Festive spike: weight Oct-Nov dates 1.5x in sampling  ║
    ╚══════════════════════════════════════════════════════════╝

    Returns:
        (customers, products, orders) — three lists of dicts
    """
    random.seed(seed)

    # ── YOUR CODE HERE ────────────────────────────────────────

    # STEP 1: Generate customers
    # Hint: use random.choices(population, weights=...) for loyalty_segment
    # to get realistic Bronze > Silver > Gold > Platinum distribution
    customers = []
    # ... implement ...

    # STEP 2: Generate products
    # Hint: define sub_category lookup per category
    # Hint: use random.gauss(3.8, 0.6) for rating, clamp to [1,5]
    products = []
    # ... implement ...

    # STEP 3: Generate orders
    # Hint: filter to active products only before sampling
    # Hint: build a date_weights list that upweights Oct & Nov
    orders = []
    # ... implement ...

    return customers, products, orders


# ─────────────────────────────────────────────────────────────────────────────
# REFERENCE IMPLEMENTATION (shown AFTER the exercise)
# Candidates should not look at this until they've attempted the exercise
# ─────────────────────────────────────────────────────────────────────────────

def _reference_generate_all_data(
    n_customers: int = 200,
    n_products:  int = 50,
    n_orders:    int = 800,
    seed: int = 42,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Reference implementation. Do NOT look at this before attempting the exercise."""
    random.seed(seed)

    # ── Customers ─────────────────────────────────────────────
    loyalty_segments  = ["Bronze", "Silver", "Gold", "Platinum"]
    loyalty_weights   = [45, 35, 14, 6]
    city_tiers        = ["Tier1", "Tier2", "Tier3"]
    city_weights      = [30, 45, 25]
    categories        = ["Electronics", "Apparel", "Home", "Beauty", "Sports"]
    genders           = ["M", "F", "Other"]
    gender_weights    = [48, 48, 4]

    customers = []
    for i in range(1, n_customers + 1):
        seg = random.choices(loyalty_segments, weights=loyalty_weights)[0]
        min_age = 365 if seg == "Platinum" else 30
        customers.append({
            "customer_id":       f"CUS_{i:04d}",
            "age":               int(min(70, max(18, random.gauss(34, 10)))),
            "gender":            random.choices(genders, weights=gender_weights)[0],
            "city_tier":         random.choices(city_tiers, weights=city_weights)[0],
            "loyalty_segment":   seg,
            "account_age_days":  random.randint(min_age, 1825),
            "preferred_category":random.choice(categories),
            "email_opt_in":      random.random() > 0.3,
        })

    # ── Products ──────────────────────────────────────────────
    sub_cats = {
        "Electronics": ["Smartphones", "Laptops", "Headphones", "Tablets", "Cameras"],
        "Apparel":     ["T-Shirts", "Jeans", "Dresses", "Jackets", "Ethnic Wear"],
        "Home":        ["Cookware", "Bedding", "Storage", "Decor", "Lighting"],
        "Beauty":      ["Serum", "Moisturiser", "Lipstick", "Sunscreen", "Hair Care"],
        "Sports":      ["Running Shoes", "Yoga Mat", "Dumbbells", "Cycles", "Swimwear"],
    }
    brand_tiers   = ["Budget", "Mid", "Premium"]
    price_ranges  = {
        ("Electronics", "Budget"):  (999,  8999),
        ("Electronics", "Mid"):     (9000, 29999),
        ("Electronics", "Premium"): (30000,99999),
        ("Apparel",     "Budget"):  (199,  599),
        ("Apparel",     "Mid"):     (600,  2499),
        ("Apparel",     "Premium"): (2500, 12000),
        ("Home",        "Budget"):  (299,  1499),
        ("Home",        "Mid"):     (1500, 8999),
        ("Home",        "Premium"): (9000, 35000),
        ("Beauty",      "Budget"):  (99,   499),
        ("Beauty",      "Mid"):     (500,  2999),
        ("Beauty",      "Premium"): (3000, 15000),
        ("Sports",      "Budget"):  (299,  1999),
        ("Sports",      "Mid"):     (2000, 9999),
        ("Sports",      "Premium"): (10000,49999),
    }

    products = []
    for i in range(1, n_products + 1):
        cat   = random.choice(categories)
        tier  = random.choices(brand_tiers, weights=[40, 40, 20])[0]
        pmin, pmax = price_ranges[(cat, tier)]
        price = round(random.uniform(pmin, pmax), -1)
        disc  = round(random.uniform(15, 50) if tier == "Budget"
                      else random.uniform(5, 30) if tier == "Mid"
                      else random.uniform(0, 15), 1)
        stock = random.randint(0, 500)
        products.append({
            "product_id":   f"PRD_{i:04d}",
            "category":     cat,
            "sub_category": random.choice(sub_cats[cat]),
            "brand_tier":   tier,
            "base_price":   price,
            "discount_pct": disc,
            "stock_units":  stock,
            "rating":       round(min(5.0, max(1.0, random.gauss(3.8, 0.6))), 1),
            "is_active":    stock > 0,
        })

    # ── Orders ────────────────────────────────────────────────
    active_products = [p for p in products if p["is_active"]]
    prod_map   = {p["product_id"]: p for p in products}
    pay_methods = ["UPI", "Card", "Wallet", "COD"]

    start = date(2023, 6, 1)
    all_dates = [start + timedelta(days=d) for d in range(365)]
    # Festive spike: Oct (month 10) and Nov (month 11) get 1.5x weight
    date_weights = [1.5 if d.month in (10, 11) else 1.0 for d in all_dates]

    loyalty_order_freq = {"Bronze": 1, "Silver": 2, "Gold": 3, "Platinum": 5}
    orders = []
    oid = 1

    # Distribute orders proportionally to loyalty
    for cust in customers:
        freq  = loyalty_order_freq[cust["loyalty_segment"]]
        n_ord = max(1, int(random.gauss(freq, 1)))
        pay_w = [40, 35, 15, 10] if cust["loyalty_segment"] in ("Bronze","Silver") \
                else [30, 45, 15, 10]

        for _ in range(n_ord):
            if oid > n_orders:
                break
            prod  = random.choice(active_products)
            odate = random.choices(all_dates, weights=date_weights)[0]
            qty   = random.randint(1, 3)
            fp    = round(prod["base_price"] * (1 - prod["discount_pct"]/100) * qty, 2)
            ret_rate = 0.12 if prod["category"] == "Electronics" else 0.07
            review = round(random.uniform(1, 5), 1) if random.random() < 0.4 else None
            dlv = random.randint(1, 3) if cust["city_tier"] == "Tier1" \
                  else random.randint(2, 6) if cust["city_tier"] == "Tier2" \
                  else random.randint(4, 10)

            orders.append({
                "order_id":       f"ORD_{oid:06d}",
                "customer_id":    cust["customer_id"],
                "product_id":     prod["product_id"],
                "order_date":     str(odate),
                "quantity":       qty,
                "final_price":    fp,
                "payment_method": random.choices(pay_methods, weights=pay_w)[0],
                "delivery_days":  dlv,
                "returned":       random.random() < ret_rate,
                "review_score":   review,
            })
            oid += 1
        if oid > n_orders:
            break

    return customers, products, orders


if __name__ == "__main__":
    # Generate data and run validator
    customers, products, orders = _reference_generate_all_data()
    print(type(customers), len(customers))
    print(customers[0:10])  # print first 10 customers as sample

    print(type(products), len(products))
    print(products[0:10])  # print first 10 products as sample
    print(type(orders), len(orders))
    print(orders[0:10])  # print first 10 orders as sample
    validator = DataValidator(customers, products, orders)
    validator.run_all()