"""
Retail360 - Step 1: Data Ingestion
====================================
Downloads the Olist Brazilian E-commerce dataset from Kaggle
and loads all CSV files into pandas DataFrames for inspection.

Dataset: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
"""

import os
import pandas as pd

# ── CONFIG ─────────────────────────────────────────────────────────────────
RAW_DATA_DIR = "data/raw"

# ── SETUP ──────────────────────────────────────────────────────────────────
def setup_directories():
    """Create local folder structure for the project."""
    folders = ["data/raw", "data/processed", "output/charts", "output/reports"]
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
    print("Folder structure created.")


def download_dataset():
    """
    Downloads the Olist dataset using the Kaggle API.

    SETUP STEPS (do once):
    1. Go to https://www.kaggle.com/settings → API → Create New Token
    2. This downloads kaggle.json to your Downloads folder
    3. Move it to: C:/Users/<YourName>/.kaggle/kaggle.json  (Windows)
                   ~/.kaggle/kaggle.json                    (Mac/Linux)
    4. Run this script
    """
    print("Downloading Olist dataset from Kaggle...")
    os.system(f"kaggle datasets download -d olistbr/brazilian-ecommerce -p {RAW_DATA_DIR} --unzip")
    print(f"Dataset downloaded to: {RAW_DATA_DIR}/")


def load_all_tables():
    """Load all Olist CSV files into a dictionary of DataFrames."""
    csv_files = {
        "orders":        "olist_orders_dataset.csv",
        "order_items":   "olist_order_items_dataset.csv",
        "customers":     "olist_customers_dataset.csv",
        "products":      "olist_products_dataset.csv",
        "sellers":       "olist_sellers_dataset.csv",
        "payments":      "olist_order_payments_dataset.csv",
        "reviews":       "olist_order_reviews_dataset.csv",
        "categories":    "product_category_name_translation.csv",
        "geolocation":   "olist_geolocation_dataset.csv",
    }

    tables = {}
    for name, filename in csv_files.items():
        filepath = os.path.join(RAW_DATA_DIR, filename)
        if os.path.exists(filepath):
            tables[name] = pd.read_csv(filepath)
            print(f"  Loaded '{name}': {tables[name].shape[0]:,} rows × {tables[name].shape[1]} columns")
        else:
            print(f"  WARNING: {filename} not found — skipping")

    return tables


def inspect_tables(tables):
    """Print a quick summary of each table — schema and null counts."""
    print("\n" + "="*60)
    print("DATASET OVERVIEW")
    print("="*60)

    for name, df in tables.items():
        print(f"\n[ {name.upper()} ]")
        print(f"  Shape     : {df.shape[0]:,} rows × {df.shape[1]} columns")
        print(f"  Columns   : {list(df.columns)}")
        null_counts = df.isnull().sum()
        null_cols = null_counts[null_counts > 0]
        if len(null_cols) > 0:
            print(f"  Nulls     : {dict(null_cols)}")
        else:
            print(f"  Nulls     : None")


# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("RETAIL360 — Step 1: Ingestion")
    print("-" * 40)

    setup_directories()
    download_dataset()
    tables = load_all_tables()
    inspect_tables(tables)

    print("\nStep 1 complete. Run 02_clean_transform.py next.")
