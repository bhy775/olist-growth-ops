from __future__ import annotations

import html
import os
from calendar import monthrange
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from src.analytics import (
    available_states,
    category_payload,
    date_bounds,
    fulfillment_payload,
    overview_payload,
)
from src.charts import (
    category_bar,
    category_opportunity,
    delivery_impact,
    revenue_trend,
    state_late_rates,
)


PROJECT_ROOT = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.environ.get("OLIST_DEMO_DATABASE", PROJECT_ROOT / "database" / "warehouse.duckdb")
)

st.set_page_config(
    page_title="Olist Growth Ops",
    page_icon="◫",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --navy: #172A3A;
        --ink: #243B4A;
        --orange: #E76F51;
        --gold: #E9C46A;
        --teal: #2A9D8F;
        --cream: #F7F3EA;
        --line: #DED7C9;
    }
    .stApp {
        background:
            radial-gradient(circle at 88% 2%, rgba(233,196,106,.18), transparent 22rem),
            linear-gradient(180deg, #FAF7F0 0%, #F7F3EA 100%);
    }
    .block-container {
        max-width: 1320px;
        padding-top: 1.7rem;
        padding-bottom: 3rem;
    }
    [data-testid="stSidebar"] {
        background: #172A3A;
        border-right: 1px solid rgba(255,255,255,.08);
    }
    [data-testid="stSidebar"] * {
        color: #F7F3EA;
    }
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .stCaption {
        color: #C8D0D6 !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-baseweb="input"] > div {
        background: rgba(255,255,255,.08);
        border-color: rgba(255,255,255,.15);
    }
    .brand-kicker {
        color: #E9C46A;
        font-size: .72rem;
        font-weight: 800;
        letter-spacing: .16em;
        text-transform: uppercase;
        margin-bottom: .35rem;
    }
    .brand-title {
        color: white;
        font-size: 1.55rem;
        font-weight: 800;
        line-height: 1.1;
        margin-bottom: .55rem;
    }
    .brand-copy {
        color: #B8C2CA;
        font-size: .84rem;
        line-height: 1.55;
        margin-bottom: 1.3rem;
    }
    .hero {
        border: 1px solid rgba(23,42,58,.12);
        background: rgba(255,255,255,.48);
        border-radius: 18px;
        padding: 1.15rem 1.25rem;
        margin-bottom: 1rem;
    }
    .hero-pill {
        display: inline-block;
        background: #172A3A;
        color: white;
        border-radius: 999px;
        padding: .3rem .65rem;
        font-size: .68rem;
        font-weight: 800;
        letter-spacing: .11em;
        text-transform: uppercase;
        margin-bottom: .65rem;
    }
    .hero h1 {
        color: #172A3A;
        font-size: clamp(1.85rem, 4vw, 3.15rem);
        letter-spacing: -.045em;
        line-height: 1.02;
        margin: 0 0 .5rem;
    }
    .hero p {
        color: #526673;
        font-size: .97rem;
        line-height: 1.6;
        max-width: 70rem;
        margin: 0;
    }
    .kpi {
        min-height: 116px;
        border: 1px solid rgba(23,42,58,.12);
        background: rgba(255,255,255,.58);
        border-radius: 14px;
        padding: .85rem .95rem;
        box-shadow: 0 8px 24px rgba(23,42,58,.035);
    }
    .kpi-label {
        color: #667784;
        font-size: .74rem;
        font-weight: 700;
        letter-spacing: .04em;
        margin-bottom: .5rem;
    }
    .kpi-value {
        color: #172A3A;
        font-size: 1.55rem;
        font-weight: 800;
        line-height: 1.1;
        white-space: nowrap;
    }
    .kpi-delta {
        color: #647783;
        font-size: .72rem;
        margin-top: .48rem;
    }
    .delta-good { color: #2A9D8F; font-weight: 800; }
    .delta-bad { color: #C8574A; font-weight: 800; }
    .delta-flat { color: #72818B; font-weight: 800; }
    .insight {
        border-left: 4px solid #E76F51;
        background: rgba(231,111,81,.075);
        border-radius: 0 12px 12px 0;
        padding: .85rem 1rem;
        margin: .6rem 0 1rem;
        color: #243B4A;
        font-size: .91rem;
        line-height: 1.65;
    }
    .insight strong {
        color: #172A3A;
    }
    .section-title {
        color: #172A3A;
        font-size: 1.12rem;
        font-weight: 800;
        margin: 1.15rem 0 .2rem;
    }
    .section-copy {
        color: #667784;
        font-size: .82rem;
        margin-bottom: .7rem;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(23,42,58,.12);
        border-radius: 12px;
        overflow: hidden;
    }
    .footer-note {
        color: #75848E;
        font-size: .72rem;
        border-top: 1px solid #DED7C9;
        margin-top: 1.4rem;
        padding-top: .8rem;
    }
    @media (max-width: 700px) {
        .kpi-value { font-size: 1.25rem; }
        .hero { padding: .95rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def open_database(database_path: str) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database_path, read_only=True)


def _connect(database_path: str) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database_path, read_only=True)


@st.cache_data(ttl=900)
def load_date_bounds(database_path: str) -> tuple[date, date]:
    con = _connect(database_path)
    try:
        return date_bounds(con)
    finally:
        con.close()


@st.cache_data(ttl=900)
def load_states(database_path: str) -> list[str]:
    con = _connect(database_path)
    try:
        return available_states(con)
    finally:
        con.close()


@st.cache_data(ttl=900)
def load_overview(
    database_path: str, start: date, end: date, states: tuple[str, ...]
) -> dict[str, object]:
    con = _connect(database_path)
    try:
        return overview_payload(con, start, end, states)
    finally:
        con.close()


@st.cache_data(ttl=900)
def load_fulfillment(
    database_path: str, start: date, end: date, states: tuple[str, ...]
) -> dict[str, pd.DataFrame]:
    con = _connect(database_path)
    try:
        return fulfillment_payload(con, start, end, states)
    finally:
        con.close()


@st.cache_data(ttl=900)
def load_categories(
    database_path: str, start: date, end: date, states: tuple[str, ...]
) -> dict[str, object]:
    con = _connect(database_path)
    try:
        return category_payload(con, start, end, states)
    finally:
        con.close()


def compact_money(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"R$ {value / 1_000:.1f}K"
    return f"R$ {value:,.0f}"


def ratio_change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return current / previous - 1


def pct(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "无可比基数"
    return f"{value:+.{digits}%}"


def delta_html(value: float | None, positive_is_good: bool = True, suffix: str = "同比") -> str:
    if value is None:
        return '<span class="delta-flat">无可比基数</span>'
    good = value >= 0 if positive_is_good else value <= 0
    css = "delta-good" if good else "delta-bad"
    return f'{suffix} <span class="{css}">{pct(value)}</span>'


def points_delta(current: float, previous: float) -> str:
    change = (current - previous) * 100
    css = "delta-good" if change >= 0 else "delta-bad"
    return f'同比 <span class="{css}">{change:+.2f} 分</span>'


def rate_points_delta(current: float, previous: float) -> str:
    change = (current - previous) * 100
    css = "delta-good" if change <= 0 else "delta-bad"
    return f'同比 <span class="{css}">{change:+.2f} pct</span>'


def metric_card(label: str, value: str, delta: str) -> None:
    st.markdown(
        f"""
        <div class="kpi">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, copy: str) -> None:
    st.markdown(
        f'<div class="section-title">{html.escape(title)}</div>'
        f'<div class="section-copy">{html.escape(copy)}</div>',
        unsafe_allow_html=True,
    )


def insight(content: str) -> None:
    st.markdown(f'<div class="insight">{content}</div>', unsafe_allow_html=True)


def render_header() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-pill">Decision-ready analytics</div>
            <h1>增长背后，履约是否跟得上？</h1>
            <p>
                用订单、支付、商品、卖家与评价数据拆解 Olist 的经营质量。
                重点不是展示更多图表，而是定位收入增长、配送体验和品类投入之间的冲突。
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_category_table(frame: pd.DataFrame) -> pd.DataFrame:
    display = frame.copy()
    if "revenue" in display:
        display["收入"] = display["revenue"].map(compact_money)
    if "orders" in display:
        display["订单"] = display["orders"].map(lambda value: f"{value:,.0f}")
    if "avg_review" in display:
        display["平均评分"] = display["avg_review"].map(lambda value: f"{value:.2f}")
    if "late_rate" in display:
        display["晚到率"] = display["late_rate"].map(lambda value: f"{value:.1%}")
    if "growth_rate" in display:
        display["同比"] = display["growth_rate"].map(lambda value: f"{value:+.1%}")
    display = display.rename(columns={"category": "品类"})
    keep = [column for column in ["品类", "订单", "收入", "平均评分", "晚到率", "同比"] if column in display]
    return display[keep]


if not DATABASE_PATH.exists():
    st.error(f"未找到分析数据库：{DATABASE_PATH}")
    st.code("python scripts/rebuild.py --download")
    st.stop()

database_key = str(DATABASE_PATH.resolve())
min_date, max_date = load_date_bounds(database_key)
all_states = load_states(database_key)
default_start = max(min_date, date(2018, 1, 1))
input_max_date = date(max_date.year, max_date.month, monthrange(max_date.year, max_date.month)[1])
default_end = min(input_max_date, date(2018, 8, 31))

with st.sidebar:
    st.markdown(
        """
        <div class="brand-kicker">Portfolio case study</div>
        <div class="brand-title">Olist Growth Lab</div>
        <div class="brand-copy">
            SQL 建模 + 业务分析 + 交互式决策看板<br>
            DuckDB · dbt · Streamlit
        </div>
        """,
        unsafe_allow_html=True,
    )
    page = st.radio(
        "分析视图",
        ["经营总览", "履约体验", "品类机会"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    selected_range = st.date_input(
        "分析周期",
        value=(default_start, default_end),
        min_value=min_date,
        max_value=input_max_date,
        format="YYYY-MM-DD",
    )
    if isinstance(selected_range, tuple) and len(selected_range) == 2:
        start_date, end_date = selected_range
    else:
        start_date, end_date = min_date, max_date
    if start_date > end_date:
        st.error("开始日期不能晚于结束日期。")
        st.stop()

    selected_states = st.multiselect(
        "客户州",
        options=all_states,
        default=[],
        placeholder="留空表示全部州",
    )
    st.caption(
        f"数据覆盖 {min_date:%Y-%m-%d} 至 {max_date:%Y-%m-%d}。"
        "默认使用 2018 年 1–8 月，并与去年同期比较。"
    )

state_tuple = tuple(selected_states)
render_header()

if page == "经营总览":
    payload = load_overview(database_key, start_date, end_date, state_tuple)
    current = payload["current"]
    previous = payload["previous"]
    monthly = payload["monthly"]
    top_categories = payload["top_categories"]

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card(
            "已交付收入",
            compact_money(current["revenue"]),
            delta_html(ratio_change(current["revenue"], previous["revenue"])),
        )
    with col2:
        metric_card(
            "订单数",
            f"{current['orders']:,.0f}",
            delta_html(ratio_change(current["orders"], previous["orders"])),
        )
    with col3:
        metric_card(
            "客单价",
            compact_money(current["aov"]),
            delta_html(ratio_change(current["aov"], previous["aov"])),
        )
    with col4:
        metric_card(
            "平均评分",
            f"{current['avg_review']:.2f} / 5",
            points_delta(current["avg_review"], previous["avg_review"]),
        )

    top_category_row = top_categories.iloc[0] if not top_categories.empty else None
    top_share = (
        top_category_row["revenue"] / current["revenue"]
        if top_category_row is not None and current["revenue"] > 0
        else 0
    )
    revenue_growth = ratio_change(current["revenue"], previous["revenue"])
    insight(
        f"<strong>增长主要来自订单规模，</strong>收入同比 "
        f"{pct(revenue_growth)}，客单价同比 "
        f"{pct(ratio_change(current['aov'], previous['aov']))}。"
        f"当前复购率仅 <strong>{current['repeat_rate']:.1%}</strong>，"
        f"说明增长仍高度依赖持续获客；"
        f"{html.escape(str(top_category_row['category'])) if top_category_row is not None else '头部品类'}"
        f" 贡献约 <strong>{top_share:.1%}</strong> 的收入，也需要同时关注品类集中风险。"
    )

    left, right = st.columns([1.45, 1])
    with left:
        section("收入与订单趋势", "柱形为已交付收入，折线为订单量；两者走势分离时，增长质量需要进一步拆解。")
        if monthly.empty:
            st.info("当前筛选条件下没有可用数据。")
        else:
            st.plotly_chart(revenue_trend(monthly), width="stretch", config={"displayModeBar": False})
    with right:
        section("收入最高品类", "颜色代表平均评分；规模大但颜色偏红的品类值得优先排查。")
        if top_categories.empty:
            st.info("当前筛选条件下没有可用数据。")
        else:
            st.plotly_chart(category_bar(top_categories), width="stretch", config={"displayModeBar": False})

    section("经营健康度", "补充指标用于区分“收入增长”与“增长质量”。")
    health1, health2, health3 = st.columns(3)
    with health1:
        metric_card(
            "晚到率",
            f"{current['late_rate']:.2%}",
            rate_points_delta(current["late_rate"], previous["late_rate"]),
        )
    with health2:
        metric_card("复购率", f"{current['repeat_rate']:.2%}", "期间内下单 2 次及以上的客户占比")
    with health3:
        metric_card(
            "分析订单量",
            f"{current['orders']:,.0f}",
            f"覆盖 {current['customers']:,.0f} 位独立客户",
        )

    st.dataframe(
        format_category_table(top_categories),
        hide_index=True,
        width="stretch",
        height=315,
    )

elif page == "履约体验":
    payload = load_fulfillment(database_key, start_date, end_date, state_tuple)
    overview = load_overview(database_key, start_date, end_date, state_tuple)
    current = overview["current"]
    bands = payload["delivery_bands"]
    states = payload["state_performance"]
    category_risk = payload["category_risk"]

    on_time = bands.loc[bands["delivery_bucket"] == "准时/提前"].iloc[0] if not bands.empty else None
    four_seven = bands.loc[bands["delivery_bucket"] == "晚到 4-7 天"]
    four_seven = four_seven.iloc[0] if not four_seven.empty else None
    worst_state = states.iloc[0] if not states.empty else None
    weakest_category = category_risk.iloc[0] if not category_risk.empty else None

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("整体晚到率", f"{current['late_rate']:.2%}", "已交付订单中晚于承诺日期")
    with col2:
        metric_card(
            "准时平均评分",
            f"{on_time['avg_review']:.2f}" if on_time is not None else "N/A",
            "准时或提前交付",
        )
    with col3:
        metric_card(
            "晚到 4–7 天评分",
            f"{four_seven['avg_review']:.2f}" if four_seven is not None else "N/A",
            f"低分率 {four_seven['low_review_rate']:.1%}" if four_seven is not None else "暂无数据",
        )
    with col4:
        metric_card(
            "高风险州",
            html.escape(str(worst_state["state"])) if worst_state is not None else "N/A",
            f"晚到率 {worst_state['late_rate']:.1%}" if worst_state is not None else "暂无数据",
        )

    if on_time is not None and four_seven is not None:
        insight(
            f"<strong>履约延迟与低评分呈现明显的分层关系。</strong>"
            f"准时订单平均评分 {on_time['avg_review']:.2f}，晚到 4–7 天骤降至 "
            f"{four_seven['avg_review']:.2f}，低分率从 {on_time['low_review_rate']:.1%} "
            f"升至 {four_seven['low_review_rate']:.1%}。"
            "这支持把配送时效作为客户体验的一级经营指标，但不应直接解读为严格因果关系。"
        )

    left, right = st.columns([1.25, 1])
    with left:
        section("晚到天数与评分", "按承诺送达日期计算延迟；右轴为平均评分。")
        if bands.empty:
            st.info("当前筛选条件下没有可用数据。")
        else:
            st.plotly_chart(delivery_impact(bands), width="stretch", config={"displayModeBar": False})
    with right:
        section("高风险州", "仅展示样本不少于 100 单的州，按晚到率排序。")
        if states.empty:
            st.info("当前筛选条件下没有可用数据。")
        else:
            st.plotly_chart(state_late_rates(states), width="stretch", config={"displayModeBar": False})

    section("履约优先队列", "先找“规模不小、评分偏低”的品类，再结合晚到率判断是物流问题还是商品体验问题。")
    risk_table = format_category_table(category_risk.head(12))
    st.dataframe(risk_table, hide_index=True, width="stretch", height=355)
    if weakest_category is not None:
        insight(
            f"评分最低的重点品类为 <strong>{html.escape(str(weakest_category['category']))}</strong>"
            f"（{weakest_category['avg_review']:.2f} 分），晚到率 "
            f"{weakest_category['late_rate']:.1%}。建议把它拆成“物流延误”和“商品/描述问题”"
            "两个原因池，而不是直接归咎于配送。"
        )

else:
    payload = load_categories(database_key, start_date, end_date, state_tuple)
    frame = payload["categories"]
    previous_start = payload["previous_start"]
    previous_end = payload["previous_end"]

    if frame.empty:
        st.info("当前筛选条件下没有足够的同比样本。请扩大日期范围或区域。")
        st.stop()

    total_revenue = frame["revenue"].sum()
    opportunity = frame[(frame["growth_rate"] >= 0.75) & (frame["avg_review"] < 4.10)]
    leaders = frame.sort_values("revenue", ascending=False)
    median_growth = frame["growth_rate"].median()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("重点品类收入", compact_money(total_revenue), "当前分析周期内合计")
    with col2:
        metric_card("同比中位数", f"{median_growth:+.1%}", f"对比 {previous_start} 至 {previous_end}")
    with col3:
        metric_card("高增长低评分品类", f"{len(opportunity)} 个", "同比 ≥75% 且评分 <4.10")
    with col4:
        top_name = str(leaders.iloc[0]["category"]).replace("_", " ")
        metric_card("收入第一", top_name, compact_money(float(leaders.iloc[0]["revenue"])))

    if len(opportunity):
        names = "、".join(
            item.replace("_", " ")
            for item in opportunity.sort_values("revenue", ascending=False)["category"].head(3)
        )
        insight(
            f"<strong>优先关注：{html.escape(names)}。</strong>"
            "这些品类收入增长快，但平均评分低于 4.10。建议按“高增长优先级 × 低体验风险”"
            "配置运营资源，先解决评价和质量问题，再继续放大流量投入。"
        )
    else:
        insight(
            "当前没有同时满足“高增长、低评分”的重点品类。下一步应检查评分高但增长停滞的品类，"
            "判断是否存在流量、定价或供给约束。"
        )

    left, right = st.columns([1.35, 1])
    with left:
        section(
            "品类机会矩阵",
            "横轴为同比收入增长，纵轴为平均评分，气泡大小代表收入，颜色代表晚到率。",
        )
        st.plotly_chart(
            category_opportunity(frame),
            width="stretch",
            config={"displayModeBar": False},
        )
    with right:
        section("高增长低评分", "同时满足同比增速 ≥75%、平均评分 <4.10 的品类。")
        if opportunity.empty:
            st.success("当前没有落入预警象限的重点品类。")
        else:
            st.dataframe(
                format_category_table(opportunity.head(12)),
                hide_index=True,
                width="stretch",
                height=415,
            )

    section("收入头部品类", "结合收入规模与评分决定投入顺序；增长并非唯一决策依据。")
    st.dataframe(
        format_category_table(leaders.head(15)),
        hide_index=True,
        width="stretch",
        height=520,
    )

st.markdown(
    """
    <div class="footer-note">
        口径：收入使用已交付订单的支付金额；品类收入使用商品价格加运费。
    同比对比为所选周期往前平移一年。配送结果与评分是观察性关联，不作为严格因果推断。
    数据源：Olist Brazilian E-Commerce Public Dataset。
    </div>
    """,
    unsafe_allow_html=True,
)

