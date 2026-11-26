# Sales ETL Pipeline — Python + SQLite

A small, complete ETL (Extract, Transform, Load) pipeline for sales data.
It takes a messy sales file, cleans it, loads it into a database, and
prints a sales summary.

## The problem

The raw file (`sales_raw.csv`, 375 rows of fictional sales from Jan–Jun 2026)
is messy on purpose, the way real data is messy:

- 15 exact duplicate rows
- dates in two different formats (`2026-03-17` and `03/17/2026`)
- product names in mixed case (`laptop` vs `Laptop`)
- missing regions and missing prices
- quantities of 0 or less (returns / cancelled orders)

## What the pipeline does

1. **Extract** — reads `sales_raw.csv`
2. **Transform** — removes duplicates, standardises dates to `YYYY-MM-DD`,
   fixes product names, fills a missing Region with `Unknown`, drops rows
   with a missing price or a bad quantity, calculates
   `Sales = Quantity x UnitPrice`, and adds a `Month` column
3. **Load** — saves the clean data to a SQLite database (`sales.db`)
   and a clean CSV file (`clean_sales.csv`)
4. **Analyse** — prints total sales, sales by region, top products,
   and the monthly trend

## How to run it

```bash
python3 etl_pipeline.py
```

Python 3 only — standard library, nothing to install. Running it creates
`sales.db` and `clean_sales.csv`.

## Result (from the sample data)

- 375 rows in → **350 clean rows out**
  (15 duplicates, 5 missing prices, 5 bad quantities removed;
  18 missing regions filled in as `Unknown`)
- **Total sales: $194,879.52**
- Top region: Montreal ($43,253.80) · Top product: Laptop ($102,598.86)

## Files

| File | What it is |
|---|---|
| `etl_pipeline.py` | The pipeline — extract, transform, load, analyse |
| `sales_raw.csv` | The messy input data (fictional sample data) |
| `clean_sales.csv` | The cleaned output, ready for a dashboard |
| `README.md` | This file |

## What is next

The cleaned file (`clean_sales.csv`) is the input for the second project:
a **Sales Dashboard in Tableau** — sales by region, top products, and the
monthly trend, built from this clean data.
