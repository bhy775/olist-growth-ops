from __future__ import annotations

from datetime import date

import duckdb
import pandas as pd


def _state_filter(states: tuple[str, ...]) -> tuple[str, list[str]]:
    if not states:
        return "", []
    placeholders = ", ".join("?" for _ in states)
    return f" and customer_state in ({placeholders})", list(states)


def _shift_year(value: date | pd.Timestamp, years: int) -> date:
    day = min(value.day, 28) if value.month == 2 and value.day == 29 else value.day
    return value.replace(year=value.year + years, day=day)


def date_bounds(con: duckdb.DuckDBPyConnection) -> tuple[date, date]:
    row = con.execute(
        """
        select min(purchase_date), max(purchase_date)
        from fact_orders
        where is_delivered and is_valid_order
        """
    ).fetchone()
    return row[0], row[1]


def available_states(con: duckdb.DuckDBPyConnection) -> list[str]:
    rows = con.execute(
        """
        select distinct customer_state
        from fact_orders
        where is_delivered and customer_state is not null
        order by 1
        """
    ).fetchall()
    return [row[0] for row in rows]


def _period_metrics(
    con: duckdb.DuckDBPyConnection,
    start: date,
    end: date,
    states: tuple[str, ...],
) -> dict[str, float]:
    state_sql, state_params = _state_filter(states)
    row = con.execute(
        f"""
        with order_scope as (
            select *
            from fact_orders
            where is_delivered
              and purchase_date between ? and ?
              {state_sql}
        ),
        customer_orders as (
            select customer_unique_id, count(*) as order_count
            from order_scope
            group by customer_unique_id
        )
        select
            coalesce(sum(o.order_value), 0) as revenue,
            count(*) as orders,
            count(distinct o.customer_unique_id) as customers,
            coalesce(avg(o.order_value), 0) as aov,
            coalesce(avg(o.review_score), 0) as avg_review,
            coalesce(avg(case when o.is_late then 1.0 else 0.0 end), 0) as late_rate,
            coalesce(
                (select avg(case when order_count > 1 then 1.0 else 0.0 end)
                 from customer_orders),
                0
            ) as repeat_rate
        from order_scope as o
        """,
        [start, end, *state_params],
    ).fetchone()
    return {
        "revenue": float(row[0]),
        "orders": int(row[1]),
        "customers": int(row[2]),
        "aov": float(row[3]),
        "avg_review": float(row[4]),
        "late_rate": float(row[5]),
        "repeat_rate": float(row[6]),
    }


def overview_payload(
    con: duckdb.DuckDBPyConnection,
    start: date,
    end: date,
    states: tuple[str, ...],
) -> dict[str, object]:
    state_sql, state_params = _state_filter(states)
    previous_start = _shift_year(start, -1)
    previous_end = _shift_year(end, -1)

    monthly = con.execute(
        f"""
        select
            purchase_month,
            sum(order_value) as revenue,
            count(*) as orders,
            avg(order_value) as aov,
            avg(review_score) as avg_review
        from fact_orders
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by purchase_month
        order by purchase_month
        """,
        [start, end, *state_params],
    ).fetchdf()

    top_categories = con.execute(
        f"""
        select
            category,
            sum(item_revenue) as revenue,
            count(distinct order_id) as orders,
            avg(review_score) as avg_review
        from fact_order_items
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by category
        order by revenue desc
        limit 8
        """,
        [start, end, *state_params],
    ).fetchdf()

    return {
        "current": _period_metrics(con, start, end, states),
        "previous": _period_metrics(con, previous_start, previous_end, states),
        "monthly": monthly,
        "top_categories": top_categories,
    }


def fulfillment_payload(
    con: duckdb.DuckDBPyConnection,
    start: date,
    end: date,
    states: tuple[str, ...],
) -> dict[str, pd.DataFrame]:
    state_sql, state_params = _state_filter(states)
    delivery_bands = con.execute(
        f"""
        select
            case
                when late_days <= 0 then '准时/提前'
                when late_days <= 3 then '晚到 1-3 天'
                when late_days <= 7 then '晚到 4-7 天'
                when late_days <= 14 then '晚到 8-14 天'
                else '晚到 15 天以上'
            end as delivery_bucket,
            case
                when late_days <= 0 then 1
                when late_days <= 3 then 2
                when late_days <= 7 then 3
                when late_days <= 14 then 4
                else 5
            end as bucket_order,
            count(*) as orders,
            avg(review_score) as avg_review,
            avg(case when review_score <= 2 then 1.0 else 0.0 end) as low_review_rate
        from fact_orders
        where is_delivered
          and review_score is not null
          and late_days is not null
          and purchase_date between ? and ?
          {state_sql}
        group by all
        order by bucket_order
        """,
        [start, end, *state_params],
    ).fetchdf()

    state_performance = con.execute(
        f"""
        select
            customer_state as state,
            count(*) as orders,
            avg(case when is_late then 1.0 else 0.0 end) as late_rate,
            avg(review_score) as avg_review,
            avg(late_days) as avg_late_days
        from fact_orders
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by customer_state
        having count(*) >= 100
        order by late_rate desc
        """,
        [start, end, *state_params],
    ).fetchdf()

    category_risk = con.execute(
        f"""
        select
            category,
            count(distinct order_id) as orders,
            sum(item_revenue) as revenue,
            avg(review_score) as avg_review,
            avg(case when is_late then 1.0 else 0.0 end) as late_rate
        from fact_order_items
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by category
        having count(distinct order_id) >= 100
        order by avg_review asc
        """,
        [start, end, *state_params],
    ).fetchdf()

    return {
        "delivery_bands": delivery_bands,
        "state_performance": state_performance,
        "category_risk": category_risk,
    }


def category_payload(
    con: duckdb.DuckDBPyConnection,
    start: date,
    end: date,
    states: tuple[str, ...],
) -> dict[str, pd.DataFrame]:
    state_sql, state_params = _state_filter(states)
    previous_start = _shift_year(start, -1)
    previous_end = _shift_year(end, -1)

    current = con.execute(
        f"""
        select
            category,
            count(distinct order_id) as orders,
            sum(item_revenue) as revenue,
            avg(review_score) as avg_review,
            avg(case when is_late then 1.0 else 0.0 end) as late_rate
        from fact_order_items
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by category
        """,
        [start, end, *state_params],
    ).fetchdf()

    previous = con.execute(
        f"""
        select
            category,
            count(distinct order_id) as previous_orders,
            sum(item_revenue) as previous_revenue
        from fact_order_items
        where is_delivered
          and purchase_date between ? and ?
          {state_sql}
        group by category
        """,
        [previous_start, previous_end, *state_params],
    ).fetchdf()

    result = current.merge(previous, on="category", how="left")
    result["growth_rate"] = (
        result["revenue"] / result["previous_revenue"].replace(0, pd.NA) - 1
    )
    result = result[
        (result["orders"] >= 100)
        & (result["revenue"] >= 20_000)
        & (result["previous_revenue"] >= 20_000)
        & result["growth_rate"].notna()
    ].copy()
    result["growth_rate"] = result["growth_rate"].astype(float)
    result["review_gap"] = result["avg_review"] - 4.10
    result = result.sort_values("revenue", ascending=False)

    return {
        "categories": result,
        "previous_start": previous_start,
        "previous_end": previous_end,
    }

