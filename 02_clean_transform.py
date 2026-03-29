"""
Retail360 - Step 2: Clean & Transform
=======================================
Cleans raw Olist data and builds an enriched master analytical table
using SQL-style joins and transformations in pandas + SQLite.

This mirrors real production data prep work — null handling,
type casting, joining tables, deriving metrics.
"""

import os
import sqlite3
import pandas as pd
import numpy as np

# ── CONFIG ─────────────────────────────────────────────────────────────────
RAW_DATA_DIR  = "data/raw"
PROC_DATA_DIR = "data/processed"
DB_PATH       = "data/retail360.db"


# ── LOAD RAW DATA ──────────────────────────────────────────────────────────
def load_raw(filename):
    return pd.read_csv(os.path.join(RAW_DATA_DIR, filename))


# ── CLEAN INDIVIDUAL TABLES ────────────────────────────────────────────────
def clean_orders(df):
    """Fix date columns, filter to delivered orders, add time features."""
    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # Keep only delivered orders for revenue analysis
    df = df[df["order_status"] == "delivered"].copy()

    # Derive time features — useful for trend analysis
    df["order_year"]  = df["order_purchase_timestamp"].dt.year
    df["order_month"] = df["order_purchase_timestamp"].dt.month
    df["order_month_name"] = df["order_purchase_timestamp"].dt.strftime("%b")
    df["order_quarter"] = df["order_purchase_timestamp"].dt.quarter
    df["order_day_of_week"] = df["order_purchase_timestamp"].dt.day_name()

    # Delivery time in days
    df["delivery_days"] = (
        df["order_delivered_customer_date"] - df["order_purchase_timestamp"]
    ).dt.days

    # Late delivery flag
    df["is_late"] = df["order_delivered_customer_date"] > df["order_estimated_delivery_date"]

    print(f"  Orders cleaned: {len(df):,} delivered orders")
    return df.dropna(subset=["order_id", "customer_id"])


def clean_order_items(df):
    """Clean order items — remove zero/negative prices."""
    df = df[df["price"] > 0].copy()
    df = df[df["freight_value"] >= 0].copy()
    df["total_item_value"] = df["price"] + df["freight_value"]
    print(f"  Order items cleaned: {len(df):,} rows")
    return df


def clean_products(df, categories_df):
    """Merge English category names onto products."""
    df = df.merge(categories_df, on="product_category_name", how="left")
    df["category"] = df["product_category_name_english"].fillna("uncategorised")
    df = df.drop(columns=["product_category_name", "product_category_name_english"])
    print(f"  Products cleaned: {len(df):,} rows")
    return df


def clean_customers(df):
    """Standardise customer state names."""
    df["customer_state"] = df["customer_state"].str.upper().str.strip()
    print(f"  Customers cleaned: {len(df):,} rows")
    return df


# ── BUILD MASTER TABLE ─────────────────────────────────────────────────────
def build_master_table(orders, items, customers, products, payments):
    """
    Join all tables into one master analytical DataFrame.

    SQL equivalent:
    SELECT o.*, c.customer_state, c.customer_city,
           i.product_id, i.price, i.freight_value, i.total_item_value,
           p.category, p.product_weight_g,
           pay.payment_type, pay.payment_value
    FROM orders o
    JOIN customers c     ON o.customer_id = c.customer_id
    JOIN order_items i   ON o.order_id = i.order_id
    JOIN products p      ON i.product_id = p.product_id
    LEFT JOIN payments pay ON o.order_id = pay.order_id
    """
    print("\nBuilding master table...")

    master = (
        orders
        .merge(customers[["customer_id", "customer_state", "customer_city"]], on="customer_id", how="left")
        .merge(items[["order_id", "product_id", "price", "freight_value", "total_item_value", "seller_id"]], on="order_id", how="left")
        .merge(products[["product_id", "category", "product_weight_g"]], on="product_id", how="left")
        .merge(
            payments.groupby("order_id").agg(
                payment_type=("payment_type", "first"),
                payment_value=("payment_value", "sum"),
                installments=("payment_installments", "max")
            ).reset_index(),
            on="order_id", how="left"
        )
    )

    print(f"  Master table built: {len(master):,} rows × {master.shape[1]} columns")
    return master


# ── LOAD INTO SQLITE ───────────────────────────────────────────────────────
def load_into_sqlite(master_df):
    """
    Load the master table into a local SQLite database.
    This lets you write and run SQL queries locally — great for interview prep
    and for generating analytics in Step 4.
    """
    print(f"\nLoading into SQLite database at: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    master_df.to_sql("sales", conn, if_exists="replace", index=False)
    conn.close()
    print(f"  Table 'sales' loaded with {len(master_df):,} rows")


# ── SAVE PROCESSED DATA ────────────────────────────────────────────────────
def save_processed(master_df):
    """Save cleaned master table as Parquet — compressed, fast, production-standard."""
    os.makedirs(PROC_DATA_DIR, exist_ok=True)
    path = os.path.join(PROC_DATA_DIR, "sales_master.parquet")
    master_df.to_parquet(path, index=False)
    size_mb = os.path.getsize(path) / (1024 * 1024)
    print(f"\nSaved: {path} ({size_mb:.1f} MB)")


# ── QUICK SANITY CHECK ─────────────────────────────────────────────────────
def sanity_check(master_df):
    """Run a few quick SQL queries to verify the data looks right."""
    conn = sqlite3.connect(DB_PATH)
    print("\n" + "="*50)
    print("SANITY CHECKS (SQL on SQLite)")
    print("="*50)

    checks = {
        "Total delivered orders":
            "SELECT COUNT(DISTINCT order_id) as cnt FROM sales",
        "Revenue range":
            "SELECT ROUND(MIN(price),2) as min_price, ROUND(MAX(price),2) as max_price FROM sales",
        "Top 5 categories by revenue":
            """SELECT category, ROUND(SUM(price),2) as revenue
               FROM sales GROUP BY category
               ORDER BY revenue DESC LIMIT 5""",
        "Orders by year":
            "SELECT order_year, COUNT(DISTINCT order_id) as orders FROM sales GROUP BY order_year ORDER BY order_year",
    }

    for label, query in checks.items():
        print(f"\n>> {label}")
        print(pd.read_sql(query, conn).to_string(index=False))

    conn.close()


# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("RETAIL360 — Step 2: Clean & Transform")
    print("-" * 40)

    print("\nLoading raw tables...")
    orders     = clean_orders(load_raw("olist_orders_dataset.csv"))
    items      = clean_order_items(load_raw("olist_order_items_dataset.csv"))
    customers  = clean_customers(load_raw("olist_customers_dataset.csv"))
    products   = clean_products(
                    load_raw("olist_products_dataset.csv"),
                    load_raw("product_category_name_translation.csv")
                 )
    payments   = load_raw("olist_order_payments_dataset.csv")

    master = build_master_table(orders, items, customers, products, payments)

    save_processed(master)
    load_into_sqlite(master)
    sanity_check(master)

    print("\nStep 2 complete. Run 03_upload_s3.py next.")
