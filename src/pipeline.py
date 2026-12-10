from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb
import kagglehub


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
SOURCE_DATABASE = PROJECT_ROOT / "data" / "warehouse.duckdb"
DEMO_DATABASE = PROJECT_ROOT / "database" / "warehouse.duckdb"

TABLE_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

DEMO_TABLES = (
    "fact_orders",
    "fact_order_items",
    "mart_delivery_impact",
    "mart_state_performance",
    "mart_category_performance",
)


def download_dataset() -> Path:
    """Download the public Olist dataset into the project workspace."""
    cache_dir = PROJECT_ROOT / ".kagglehub"
    os.environ["KAGGLEHUB_CACHE"] = str(cache_dir)
    dataset_path = Path(kagglehub.dataset_download("olistbr/brazilian-ecommerce"))

    missing = [name for name in TABLE_FILES.values() if not (dataset_path / name).exists()]
    if missing:
        raise FileNotFoundError(f"Dataset is missing expected files: {', '.join(missing)}")
    return dataset_path


def resolve_raw_data(dataset_path: Path | None = None) -> Path:
    if dataset_path is not None and dataset_path.exists():
        return dataset_path

    required = all((RAW_DATA_DIR / name).exists() for name in TABLE_FILES.values())
    if required:
        return RAW_DATA_DIR

    return download_dataset()


def load_raw_tables(dataset_path: Path) -> None:
    SOURCE_DATABASE.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(SOURCE_DATABASE))
    try:
        con.execute("create schema if not exists raw")
        for table_name, file_name in TABLE_FILES.items():
            csv_path = (dataset_path / file_name).resolve().as_posix()
            con.execute(
                f"""
                create or replace table raw.{table_name} as
                select * from read_csv_auto('{csv_path}', header = true)
                """
            )
            row_count = con.execute(f"select count(*) from raw.{table_name}").fetchone()[0]
            print(f"loaded raw.{table_name}: {row_count:,} rows")
    finally:
        con.close()


def run_dbt() -> None:
    env = os.environ.copy()
    env["OLIST_DATABASE_PATH"] = str(SOURCE_DATABASE.resolve())
    dbt_executable = Path(sys.executable).with_name("dbt.exe")
    command = [
        str(dbt_executable if dbt_executable.exists() else "dbt"),
        "build",
        "--project-dir",
        str(PROJECT_ROOT / "dbt_project"),
        "--profiles-dir",
        str(PROJECT_ROOT / "dbt_project"),
        "--no-write-json",
    ]
    subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=True)


def publish_demo_database() -> None:
    """Create a compact, read-only database for low-cost cloud deployment."""
    DEMO_DATABASE.parent.mkdir(parents=True, exist_ok=True)
    temp_database = DEMO_DATABASE.with_suffix(".building.duckdb")
    if temp_database.exists():
        temp_database.unlink()

    con = duckdb.connect(str(SOURCE_DATABASE))
    try:
        con.execute(f"attach '{temp_database.as_posix()}' as demo")
        for table_name in DEMO_TABLES:
            con.execute(
                f"create table demo.main.{table_name} as select * from main.{table_name}"
            )
        con.execute("detach demo")
        con.execute("checkpoint")
    finally:
        con.close()

    if DEMO_DATABASE.exists():
        DEMO_DATABASE.unlink()
    shutil.move(str(temp_database), str(DEMO_DATABASE))
    print(f"published {DEMO_DATABASE.relative_to(PROJECT_ROOT)} ({DEMO_DATABASE.stat().st_size / 1024 / 1024:.1f} MB)")


def rebuild(download: bool = False) -> None:
    dataset_path = download_dataset() if download else resolve_raw_data()
    print(f"using source data: {dataset_path}")
    load_raw_tables(dataset_path)
    run_dbt()
    publish_demo_database()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Olist analytics warehouse.")
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download the public Kaggle dataset even if a local copy exists.",
    )
    args = parser.parse_args()
    rebuild(download=args.download)


if __name__ == "__main__":
    main()

