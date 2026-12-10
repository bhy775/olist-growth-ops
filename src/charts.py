from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


COLORS = {
    "navy": "#172A3A",
    "ink": "#243B4A",
    "orange": "#E76F51",
    "gold": "#E9C46A",
    "teal": "#2A9D8F",
    "blue": "#3A6EA5",
    "muted": "#9BA9B4",
    "grid": "#DED7C9",
    "cream": "#F7F3EA",
}


def _style(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Aptos, Segoe UI, sans-serif", color=COLORS["ink"], size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        hoverlabel=dict(bgcolor="white", font_color=COLORS["ink"]),
    )
    fig.update_xaxes(gridcolor=COLORS["grid"], zeroline=False)
    fig.update_yaxes(gridcolor=COLORS["grid"], zeroline=False)
    return fig


def revenue_trend(frame: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=frame["purchase_month"],
            y=frame["revenue"],
            name="收入",
            marker_color=COLORS["gold"],
            hovertemplate="%{x|%Y-%m}<br>收入 R$ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=frame["purchase_month"],
            y=frame["orders"],
            name="订单数",
            mode="lines+markers",
            line=dict(color=COLORS["navy"], width=3),
            marker=dict(size=6),
            yaxis="y2",
            hovertemplate="%{x|%Y-%m}<br>订单 %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        yaxis=dict(title="收入 (R$)", tickformat=",.0f"),
        yaxis2=dict(
            title="订单数",
            overlaying="y",
            side="right",
            showgrid=False,
            tickformat=",.0f",
        ),
    )
    return _style(fig, 380)


def category_bar(frame: pd.DataFrame) -> go.Figure:
    data = frame.sort_values("revenue", ascending=True)
    fig = px.bar(
        data,
        x="revenue",
        y="category",
        orientation="h",
        color="avg_review",
        color_continuous_scale=[
            [0, COLORS["orange"]],
            [0.55, COLORS["gold"]],
            [1, COLORS["teal"]],
        ],
        range_color=(3.5, 4.4),
        labels={"revenue": "收入 (R$)", "category": "", "avg_review": "评分"},
        hover_data={"orders": ":,.0f", "avg_review": ":.2f"},
    )
    fig.update_traces(
        marker_line_width=0,
        hovertemplate="%{y}<br>收入 R$ %{x:,.0f}<br>订单 %{customdata[0]:,.0f}<br>评分 %{customdata[1]:.2f}<extra></extra>",
    )
    return _style(fig, 390)


def delivery_impact(frame: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=frame["delivery_bucket"],
            y=frame["orders"],
            name="订单数",
            marker_color=[
                COLORS["teal"],
                COLORS["gold"],
                COLORS["orange"],
                "#C8574A",
                "#9D2F2F",
            ],
            customdata=frame[["avg_review", "low_review_rate"]],
            hovertemplate="%{x}<br>订单 %{y:,.0f}<br>平均评分 %{customdata[0]:.2f}<br>低分率 %{customdata[1]:.1%}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=frame["delivery_bucket"],
            y=frame["avg_review"],
            name="平均评分",
            mode="lines+markers+text",
            text=frame["avg_review"].map(lambda value: f"{value:.2f}"),
            textposition="top center",
            line=dict(color=COLORS["navy"], width=3),
            marker=dict(size=9, color=COLORS["navy"]),
            yaxis="y2",
            hovertemplate="%{x}<br>评分 %{y:.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        yaxis=dict(title="订单数", tickformat=",.0f"),
        yaxis2=dict(
            title="平均评分",
            overlaying="y",
            side="right",
            range=[1, 5.1],
            showgrid=False,
        ),
    )
    return _style(fig, 400)


def state_late_rates(frame: pd.DataFrame) -> go.Figure:
    data = frame.sort_values("late_rate", ascending=True).tail(12)
    fig = px.bar(
        data,
        x="late_rate",
        y="state",
        orientation="h",
        color="late_rate",
        color_continuous_scale=[[0, COLORS["gold"]], [1, COLORS["orange"]]],
        labels={"late_rate": "晚到率", "state": ""},
        hover_data={"orders": ":,.0f", "avg_review": ":.2f"},
    )
    fig.update_traces(
        marker_line_width=0,
        hovertemplate="%{y}<br>晚到率 %{x:.1%}<br>订单 %{customdata[0]:,.0f}<br>评分 %{customdata[1]:.2f}<extra></extra>",
    )
    fig.update_xaxes(tickformat=".0%")
    fig.update_coloraxes(showscale=False)
    return _style(fig, 390)


def category_opportunity(frame: pd.DataFrame) -> go.Figure:
    data = frame[frame["growth_rate"].between(-0.6, 4.0)].copy()
    data["growth_display"] = data["growth_rate"]
    fig = px.scatter(
        data,
        x="growth_display",
        y="avg_review",
        size="revenue",
        color="late_rate",
        hover_name="category",
        color_continuous_scale=[[0, COLORS["teal"]], [1, COLORS["orange"]]],
        labels={
            "growth_display": "同比增长",
            "avg_review": "平均评分",
            "late_rate": "晚到率",
            "revenue": "收入",
        },
        hover_data={
            "orders": ":,.0f",
            "revenue": ":,.0f",
            "late_rate": ":.1%",
            "growth_rate": ":.1%",
        },
    )
    fig.add_vline(x=0.75, line_width=1, line_dash="dot", line_color=COLORS["muted"])
    fig.add_hline(y=4.10, line_width=1, line_dash="dot", line_color=COLORS["muted"])
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(range=[3.35, 4.45])
    fig.update_layout(
        coloraxis_colorbar=dict(title="晚到率", tickformat=".0%"),
        hoverlabel=dict(bgcolor="white"),
    )
    return _style(fig, 500)

