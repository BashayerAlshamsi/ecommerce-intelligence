#!/usr/bin/env python3
"""Generate a large, intentionally dirty synthetic e-commerce CSV.

Default output: 250,000 rows x 24 columns. No real customer information is used.

Requirements:
    python -m pip install numpy pandas

Examples:
    python generate_dirty_ecommerce.py
    python generate_dirty_ecommerce.py --rows 300000 --seed 24 --output my_dirty_data.csv

This intentionally introduces:
    * True nulls / blank CSV fields and text placeholders for missingness
    * Category-label, capitalization, whitespace and spelling inconsistencies
    * Multiple date and phone-number formats, plus invalid dates
    * Negative, zero, out-of-range and nonnumeric values
    * Malformed email addresses and invalid postal codes
    * Incorrect financial totals and inconsistent state/city combinations
    * Exact duplicate rows (and therefore nonunique order IDs)
Do NOT assume the file meets business/data-integrity rules; cleaning is the goal.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

CATEGORIES = {
    "Electronics": ["Headphones", "Monitor", "USB-C Cable", "Smartwatch"],
    "Home": ["Desk Lamp", "Coffee Maker", "Storage Box", "Pillow"],
    "Apparel": ["T-Shirt", "Jeans", "Jacket", "Sneakers"],
    "Books": ["Novel", "Textbook", "Planner", "Cookbook"],
    "Beauty": ["Shampoo", "Moisturizer", "Sunscreen", "Serum"],
    "Sports": ["Yoga Mat", "Dumbbells", "Water Bottle", "Tennis Racket"],
    "Grocery": ["Coffee Beans", "Tea", "Cereal", "Olive Oil"],
}

CITY_STATE_ZIP = [
    ("Los Angeles", "CA", "90001"),
    ("San Francisco", "CA", "94102"),
    ("New York", "NY", "10001"),
    ("Chicago", "IL", "60601"),
    ("Houston", "TX", "77001"),
    ("Miami", "FL", "33101"),
    ("Seattle", "WA", "98101"),
    ("Austin", "TX", "73301"),
    ("Boston", "MA", "02108"),
    ("Phoenix", "AZ", "85001"),
]


def sample_indices(rng: np.random.Generator, row_count: int, fraction: float) -> np.ndarray:
    """Select unique row positions for an injected issue."""
    count = max(1, round(row_count * fraction))
    return rng.choice(row_count, size=count, replace=False)


def replace_with_options(df: pd.DataFrame, column: str, indices: np.ndarray,
                         values: list[object], rng: np.random.Generator) -> None:
    """Put deliberately inconsistent or invalid choices in chosen cells."""
    df.loc[indices, column] = rng.choice(np.asarray(values, dtype=object), len(indices))


def inject_date_formats(df: pd.DataFrame, column: str, rng: np.random.Generator,
                        fraction: float) -> None:
    """Mix date conventions and put some impossible dates in a date column."""
    valid = np.flatnonzero(df[column].notna().to_numpy())
    chosen = rng.choice(valid, size=round(len(valid) * fraction), replace=False)
    parts = np.array_split(chosen, 4)
    formats = ["%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d"]
    for ix, fmt in zip(parts[:3], formats):
        dates = pd.to_datetime(df.loc[ix, column], errors="coerce")
        df.loc[ix, column] = dates.dt.strftime(fmt).to_numpy()
    replace_with_options(df, column, parts[3],
                         ["2025-02-30", "31/31/2025", "not_a_date", "2026-13-01"], rng)


def make_dataset(n_rows: int = 250_000, seed: int = 42,
                 duplicate_fraction: float = 0.008) -> pd.DataFrame:
    """Return a dirty but business-like dataset with exactly `n_rows` and 24 columns."""
    if n_rows < 1:
        raise ValueError("n_rows must be positive")
    if not (0 <= duplicate_fraction < 1):
        raise ValueError("duplicate_fraction must be between 0 (inclusive) and 1 (exclusive)")
    rng = np.random.default_rng(seed)

    categories = np.asarray(list(CATEGORIES))
    category_idx = rng.integers(0, len(categories), size=n_rows)
    category = categories[category_idx]
    product_idx = rng.integers(0, 4, size=n_rows)
    product = np.asarray([CATEGORIES[c][int(i)] for c, i in zip(category, product_idx)])
    # Product IDs uniquely identify the category + product in the CLEAN data.
    product_id = 1000 + category_idx * 4 + product_idx

    qty = rng.choice([1, 2, 3, 4, 5, 6], n_rows,
                     p=[0.40, 0.29, 0.16, 0.08, 0.05, 0.02])
    lo = np.asarray([40, 10, 12, 5, 6, 15, 3])[category_idx]
    hi = np.asarray([1400, 450, 250, 90, 170, 600, 85])[category_idx]
    unit_price = np.round(rng.uniform(lo, hi), 2)
    discount = rng.choice([0, 5, 10, 15, 20, 25, 30], n_rows,
                          p=[0.43, 0.17, 0.15, 0.10, 0.08, 0.05, 0.02])
    shipping = rng.choice([0.0, 4.99, 7.99, 12.99, 18.99], n_rows,
                          p=[0.25, 0.29, 0.25, 0.15, 0.06])
    total = np.round(qty * unit_price * (1 - discount / 100) + shipping, 2)

    start_date = pd.Timestamp("2024-01-01")
    order_offsets = rng.integers(0, 1035, size=n_rows)  # through Oct 2026
    dates = start_date + pd.to_timedelta(order_offsets, unit="D")
    transit_time = rng.integers(2, 16, size=n_rows)
    shipped_date = dates + pd.to_timedelta(rng.integers(0, 5, size=n_rows), unit="D")

    location_idx = rng.integers(0, len(CITY_STATE_ZIP), n_rows)
    city_names = np.asarray([x[0] for x in CITY_STATE_ZIP], dtype=object)
    states = np.asarray([x[1] for x in CITY_STATE_ZIP], dtype=object)
    postal_codes = np.asarray([x[2] for x in CITY_STATE_ZIP], dtype=object)
    city = city_names[location_idx].copy()
    state = states[location_idx].copy()
    zip_code = postal_codes[location_idx].copy()

    customer_num = rng.integers(1, 70_001, n_rows)
    email_domain = rng.choice(["example.com", "sample.org", "mail.test"], n_rows)
    customer_email = np.char.add(np.char.add("customer", customer_num.astype(str)),
                                 np.char.add("@", email_domain))
    customer_phone = np.array([
        f"({int(a):03d}) {int(b):03d}-{int(c):04d}"
        for a, b, c in zip(rng.integers(200, 999, n_rows),
                           rng.integers(200, 999, n_rows),
                           rng.integers(0, 9999, n_rows))], dtype=object)

    payment_methods = rng.choice(["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Cash"],
                                 n_rows, p=[.36, .27, .19, .13, .05])
    statuses = rng.choice(["Delivered", "Shipped", "Processing", "Cancelled", "Returned"],
                          n_rows, p=[.70, .12, .09, .06, .03])
    payment_statuses = rng.choice(["Paid", "Pending", "Refunded", "Failed"],
                                  n_rows, p=[.82, .09, .06, .03])

    df = pd.DataFrame({
        "order_id": [f"ORD-{i:09d}" for i in range(1, n_rows + 1)],
        "customer_id": [f"CUST-{i:06d}" for i in customer_num],
        "order_date": dates.strftime("%Y-%m-%d"),
        "ship_date": shipped_date.strftime("%Y-%m-%d"),
        "product_id": [f"PROD-{i:04d}" for i in product_id],
        "product_category": category,
        "product_name": product,
        "quantity": qty,
        "unit_price_usd": unit_price,
        "discount_pct": discount,
        "shipping_cost_usd": shipping,
        "order_total_usd": total,
        "payment_method": payment_methods,
        "payment_status": payment_statuses,
        "order_status": statuses,
        "state": state,
        "city": city,
        "postal_code": zip_code,
        "customer_age": rng.integers(18, 79, size=n_rows),
        "customer_email": customer_email,
        "phone_number": customer_phone,
        "sales_channel": rng.choice(["Website", "Mobile App", "Marketplace", "In Store"],
                                    n_rows, p=[.38, .33, .22, .07]),
        "warehouse_id": rng.choice(["WH-01", "WH-02", "WH-03", "WH-04", "WH-05"], n_rows),
        "delivery_days": transit_time,
    })

    # Some genuinely absent shipping dates exist in operational systems.
    df.loc[df["order_status"].isin(["Processing", "Cancelled"]), "ship_date"] = np.nan

    # Force object dtype in mixed-type columns before injecting strings.
    for name in ["quantity", "unit_price_usd", "discount_pct", "order_total_usd",
                 "customer_age", "delivery_days", "shipping_cost_usd"]:
        df[name] = df[name].astype(object)

    # Blank/NaN missing values across a range of columns.
    missing_rates = {
        "customer_email": .045, "phone_number": .035, "customer_age": .030,
        "unit_price_usd": .018, "discount_pct": .012, "payment_method": .025,
        "product_category": .014, "postal_code": .022, "ship_date": .016,
        "shipping_cost_usd": .010, "warehouse_id": .018, "order_total_usd": .011,
    }
    for column, frac in missing_rates.items():
        df.loc[sample_indices(rng, n_rows, frac), column] = np.nan

    # Text placeholders that may evade a naive null count.
    for column, frac in [("customer_email", .006), ("phone_number", .008),
                         ("state", .006), ("payment_method", .009),
                         ("product_category", .007), ("warehouse_id", .007)]:
        replace_with_options(df, column, sample_indices(rng, n_rows, frac),
                             ["N/A", "Unknown", "NULL", "?", " "], rng)

    # Category spellings, case, trailing/leading whitespace, synonym use.
    replace_with_options(df, "product_category", sample_indices(rng, n_rows, .050),
                         ["electronics", "ELECTRONICS", "Electronic", "Electrnics",
                          "Home & Kitchen", " home ", "Clothing", "APPAREL",
                          "beauty & care", "Sport", "Books ", "grocery"], rng)
    replace_with_options(df, "payment_method", sample_indices(rng, n_rows, .065),
                         ["credit card", "Credit-Card", "CC", "debit", "DEBIT CARD",
                          "Pay Pal", "paypal ", "APPLEPAY", "Cash ", "cash"], rng)
    replace_with_options(df, "order_status", sample_indices(rng, n_rows, .040),
                         ["delivered", "DELIVERED", "Delivred", "In Transit",
                          "canceled", "RETURN", " Processing "], rng)
    replace_with_options(df, "sales_channel", sample_indices(rng, n_rows, .035),
                         ["web", "WebSite", "mobile-app", "APP", "store", "Marketplace "], rng)
    replace_with_options(df, "city", sample_indices(rng, n_rows, .030),
                         ["new york", "LOS ANGELES", "Los Angles", "SF", "chiCAGO",
                          "Miama", "Seattle ", "AUSTIN"], rng)

    # Incompatible regional information and invalid postal codes.
    replace_with_options(df, "state", sample_indices(rng, n_rows, .012),
                         ["CA ", "California", "New York", "tx", "XX", "unknown"], rng)
    replace_with_options(df, "postal_code", sample_indices(rng, n_rows, .015),
                         ["000", "ABCDE", "12-456", "999999999", "", "N/A"], rng)
    inject_date_formats(df, "order_date", rng, .052)
    inject_date_formats(df, "ship_date", rng, .045)

    # Bad numeric entries, encoded as either numeric values or textual symbols.
    replace_with_options(df, "quantity", sample_indices(rng, n_rows, .011),
                         [-7, -2, -1, 0, "two", "??"], rng)
    replace_with_options(df, "unit_price_usd", sample_indices(rng, n_rows, .016),
                         [-90.0, -1.0, 0, 99999.0, "$29.99", "USD 45", "abc"], rng)
    replace_with_options(df, "discount_pct", sample_indices(rng, n_rows, .018),
                         [-40, -5, 110, 150, "20%", "ten", 0.5], rng)
    replace_with_options(df, "shipping_cost_usd", sample_indices(rng, n_rows, .006),
                         [-20.0, -1.0, "$4.99", "unknown"], rng)
    replace_with_options(df, "customer_age", sample_indices(rng, n_rows, .014),
                         [-5, 0, 130, 200, "twenty", "??"], rng)
    replace_with_options(df, "delivery_days", sample_indices(rng, n_rows, .013),
                         [-12, -1, 0, 180, "three", "N/A"], rng)
    replace_with_options(df, "customer_email", sample_indices(rng, n_rows, .013),
                         ["not_an_email", "someone.example.com", "name@@example.com",
                          "no-domain@", "user @gmail.com"], rng)
    replace_with_options(df, "phone_number", sample_indices(rng, n_rows, .024),
                         ["123", "+1 123 456 7890", "no phone", "(000) 000-0000",
                          "555-12-ABCD", "1234567890123456"], rng)
    replace_with_options(df, "payment_status", sample_indices(rng, n_rows, .025),
                         ["paid", "PAID", "payment pending", "re-funded", "failed "], rng)

    # Wrong total; a cleaner could recompute quantity * unit_price * (1-discount/100) + shipping.
    bad_totals = sample_indices(rng, n_rows, .024)
    df.loc[bad_totals, "order_total_usd"] = np.round(
        rng.uniform(-250, 9500, size=len(bad_totals)), 2
    ).astype(object)

    # Exact duplicate rows. No new rows are added: the final dataset has n_rows.
    dup_count = round(n_rows * duplicate_fraction)
    if dup_count:
        source = rng.choice(n_rows - dup_count, size=dup_count, replace=False)
        df.iloc[n_rows - dup_count:] = df.iloc[source].to_numpy()

    assert df.shape == (n_rows, 24), df.shape
    return df


def make_report(df: pd.DataFrame, seed: int) -> dict:
    missing = df.isna().sum()
    placeholder_tokens = {"n/a", "unknown", "null", "?", ""}
    object_cols = df.select_dtypes(include=["object", "string"]).columns
    placeholder_count = sum(
        int(df[col].dropna().astype(str).str.strip().str.lower().isin(placeholder_tokens).sum())
        for col in object_cols
    )
    return {
        "dataset": "Synthetic dirty e-commerce order records (not real customer data)",
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "random_seed": seed,
        "column_names": list(df.columns),
        "missing_cells_nan": int(missing.sum()),
        "missing_cells_by_column": {k: int(v) for k, v in missing.items() if v},
        "missing_like_placeholders_object_columns": placeholder_count,
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicated_order_id_count": int(df["order_id"].duplicated().sum()),
        "known_intentional_issues": [
            "empty cells", "missing-like placeholder strings", "inconsistent categories",
            "mixed date formats", "impossible dates", "invalid numeric fields",
            "negative values", "financial total mismatches", "invalid emails",
            "invalid phones", "state/city discrepancies", "invalid postal codes",
            "exact duplicate records"
        ],
        "data_dictionary": {
            "order_id": "Order identifier, expected unique",
            "customer_id": "Synthetic customer identifier",
            "order_date": "Date the order was placed",
            "ship_date": "Date order was shipped, if applicable",
            "product_id": "Synthetic product identifier",
            "product_category": "Product classification",
            "product_name": "Product display name",
            "quantity": "Units purchased, expected positive integer",
            "unit_price_usd": "Unit price in USD, expected nonnegative numeric",
            "discount_pct": "Discount percentage, expected between 0 and 100",
            "shipping_cost_usd": "Shipping charge in USD, expected nonnegative numeric",
            "order_total_usd": "Quantity x price after discount plus shipping",
            "payment_method": "How customer paid",
            "payment_status": "Payment processing state",
            "order_status": "Fulfilment state",
            "state": "US state abbreviation",
            "city": "US city",
            "postal_code": "US ZIP code, preserve leading zeros as text",
            "customer_age": "Customer age in years",
            "customer_email": "Synthetic contact string",
            "phone_number": "Synthetic US-format phone number",
            "sales_channel": "Sales channel (web/app/store/marketplace)",
            "warehouse_id": "Fulfilment warehouse identifier",
            "delivery_days": "Estimated days from order to delivery"
        }
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=250_000, help="number of rows (default 250000)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--output", type=Path, default=Path("dirty_ecommerce_250k.csv"))
    parser.add_argument("--report", type=Path, default=None, help="optional JSON summary path")
    args = parser.parse_args()
    data = make_dataset(n_rows=args.rows, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(args.output, index=False)
    report_path = args.report or args.output.with_suffix(".quality_report.json")
    report_path.write_text(json.dumps(make_report(data, args.seed), indent=2), encoding="utf-8")
    print(f"CSV saved: {args.output.resolve()}")
    print(f"Quality report: {report_path.resolve()}")
    print(f"Shape: {data.shape}; duplicate rows: {data.duplicated().sum():,}; "
          f"true missing cells: {data.isna().sum().sum():,}")


if __name__ == "__main__":
    main()
