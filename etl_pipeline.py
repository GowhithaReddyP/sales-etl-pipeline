#!/usr/bin/env python3
"""
Sales ETL Pipeline — Python + SQLite
=====================================
A small, complete ETL (Extract, Transform, Load) pipeline for sales data.

What it does:
  1. EXTRACT  - reads the messy raw sales file (sales_raw.csv)
  2. TRANSFORM - cleans it:
       - removes exact duplicate rows
       - standardises dates to YYYY-MM-DD (the raw file mixes two formats)
       - standardises product names (e.g. "laptop" -> "Laptop")
       - fills a missing Region with "Unknown"
       - drops rows with a missing price
       - drops rows with quantity 0 or less (returns / cancelled orders)
       - calculates Sales = Quantity x UnitPrice
       - adds a Month column (YYYY-MM) for trend analysis
  3. LOAD     - saves the clean data into a SQLite database (sales.db)
               and a clean CSV file (clean_sales.csv)
  4. ANALYSE  - prints a summary: total sales, sales by region,
               top 5 products, and the monthly sales trend

Tools: Python 3 (standard library only — no installs needed), SQLite
Data: fictional sample sales data, Jan–Jun 2026 (375 rows, deliberately messy)

How to run:
    python3 etl_pipeline.py

Then look at:
    clean_sales.csv   - the cleaned data, ready for a dashboard
    sales.db          - the same data in a SQLite database
"""
import csv
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW_FILE = HERE / "sales_raw.csv"
CLEAN_CSV = HERE / "clean_sales.csv"
DB_FILE = HERE / "sales.db"


def parse_date(raw):
    """Accept both YYYY-MM-DD and MM/DD/YYYY, return YYYY-MM-DD."""
    raw = raw.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def extract(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def transform(rows):
    """Clean the rows. Returns (clean_rows, report)."""
    report = {
        "read": len(rows),
        "duplicates_removed": 0,
        "bad_date_dropped": 0,
        "missing_price_dropped": 0,
        "bad_quantity_dropped": 0,
        "region_filled": 0,
    }
    seen = set()
    clean = []
    for r in rows:
        # exact-duplicate check (whole row, as read)
        key = tuple((r[k] or "").strip() for k in
                    ["OrderID", "OrderDate", "Region", "Product",
                     "Category", "Quantity", "UnitPrice"])
        if key in seen:
            report["duplicates_removed"] += 1
            continue
        seen.add(key)

        order_date = parse_date(r["OrderDate"] or "")
        if not order_date:
            report["bad_date_dropped"] += 1
            continue

        region = (r["Region"] or "").strip() or "Unknown"
        if region == "Unknown":
            report["region_filled"] += 1

        product = (r["Product"] or "").strip().title()
        category = (r["Category"] or "").strip()

        try:
            quantity = int(r["Quantity"])
        except (TypeError, ValueError):
            report["bad_quantity_dropped"] += 1
            continue
        if quantity <= 0:
            report["bad_quantity_dropped"] += 1
            continue

        try:
            unit_price = float(r["UnitPrice"])
        except (TypeError, ValueError):
            report["missing_price_dropped"] += 1
            continue

        sales = round(quantity * unit_price, 2)
        clean.append({
            "order_id": int(r["OrderID"]),
            "order_date": order_date,
            "month": order_date[:7],
            "region": region,
            "product": product,
            "category": category,
            "quantity": quantity,
            "unit_price": unit_price,
            "sales": sales,
        })
    return clean, report


def load(rows):
    """Save clean rows to SQLite and to a clean CSV file."""
    if DB_FILE.exists():
        DB_FILE.unlink()
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        """CREATE TABLE clean_sales (
               order_id   INTEGER,
               order_date TEXT,
               month      TEXT,
               region     TEXT,
               product    TEXT,
               category   TEXT,
               quantity   INTEGER,
               unit_price REAL,
               sales      REAL
           )"""
    )
    conn.executemany(
        """INSERT INTO clean_sales
           VALUES (:order_id, :order_date, :month, :region, :product,
                   :category, :quantity, :unit_price, :sales)""",
        rows,
    )
    conn.commit()
    conn.close()

    with open(CLEAN_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def analyse(rows):
    total_sales = sum(r["sales"] for r in rows)
    by_region = defaultdict(float)
    by_product = defaultdict(float)
    by_month = defaultdict(float)
    for r in rows:
        by_region[r["region"]] += r["sales"]
        by_product[r["product"]] += r["sales"]
        by_month[r["month"]] += r["sales"]

    print(f"\nTotal clean rows : {len(rows)}")
    print(f"Total sales      : ${total_sales:,.2f}")
    print("\nSales by region:")
    for region, amount in sorted(by_region.items(), key=lambda x: -x[1]):
        print(f"  {region:<12} ${amount:>10,.2f}")
    print("\nTop 5 products:")
    for product, amount in sorted(by_product.items(), key=lambda x: -x[1])[:5]:
        print(f"  {product:<12} ${amount:>10,.2f}")
    print("\nMonthly trend:")
    for month in sorted(by_month):
        print(f"  {month}  ${by_month[month]:>10,.2f}")


def main():
    raw_rows = extract(RAW_FILE)
    clean_rows, report = transform(raw_rows)
    load(clean_rows)

    print("=== ETL report ===")
    print(f"Rows read            : {report['read']}")
    print(f"Duplicates removed   : {report['duplicates_removed']}")
    print(f"Bad dates dropped    : {report['bad_date_dropped']}")
    print(f"Missing price dropped: {report['missing_price_dropped']}")
    print(f"Bad quantity dropped : {report['bad_quantity_dropped']}")
    print(f"Region filled in     : {report['region_filled']}")
    print(f"Rows kept            : {len(clean_rows)}")
    print(f"\nSaved: {CLEAN_CSV.name} and {DB_FILE.name}")
    analyse(clean_rows)


if __name__ == "__main__":
    main()
