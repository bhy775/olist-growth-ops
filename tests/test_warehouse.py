from __future__ import annotations

from pathlib import Path

import duckdb
import pytest
from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "warehouse.duckdb"


@pytest.fixture(scope="module")
def con():
    connection = duckdb.connect(str(DATABASE_PATH), read_only=True)
    yield connection
    connection.close()


def test_order_fact_has_one_row_per_order(con):
    duplicate_rows = con.execute(
        """
        select count(*)
        from (
            select order_id
            from fact_orders
            group by order_id
            having count(*) > 1
        )
        """
    ).fetchone()[0]
    assert duplicate_rows == 0


def test_review_scores_are_in_valid_range(con):
    invalid_scores = con.execute(
        """
        select count(*)
        from fact_orders
        where review_score is not null
          and review_score not between 1 and 5
        """
    ).fetchone()[0]
    assert invalid_scores == 0


def test_financial_values_are_non_negative(con):
    invalid_orders = con.execute(
        """
        select count(*)
        from fact_orders
        where order_value < 0
           or product_value < 0
           or freight_value < 0
        """
    ).fetchone()[0]
    assert invalid_orders == 0


def test_delivery_delay_groups_have_distinct_review_levels(con):
    frame = con.execute(
        """
        select delivery_bucket, avg_review
        from mart_delivery_impact
        order by bucket_order
        """
    ).fetchdf()
    on_time = frame.loc[frame["delivery_bucket"] == "on_time_or_early", "avg_review"].iloc[0]
    late = frame.loc[frame["delivery_bucket"] == "4-7 days late", "avg_review"].iloc[0]
    assert on_time > late + 1.5


def test_category_mart_contains_meaningful_volume(con):
    categories = con.execute(
        "select count(*) from mart_category_performance where orders >= 100"
    ).fetchone()[0]
    assert categories >= 20


def test_dashboard_loads_all_views():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=40).run()
    assert not app.exception

    for page in ["经营总览", "履约体验", "品类机会"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception

