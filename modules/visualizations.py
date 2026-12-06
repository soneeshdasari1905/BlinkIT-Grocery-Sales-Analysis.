"""Interactive Plotly charts and statistical Matplotlib/Seaborn visualizations."""

from __future__ import annotations

from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

NAVY_DARK = "#0A192F"
NAVY_MID = "#1D3557"
BLINKIT_GREEN = "#0C831F"
BLINKIT_LIME = "#54B226"
BLINKIT_GOLD = "#F8CB46"
SLATE_GREY = "#64748B"

BLINKIT_PALETTE = [
    "#0C831F",
    "#0A192F",
    "#2A9D8F",
    "#1D3557",
    "#54B226",
    "#E9C46A",
    "#457B9D",
    "#264653",
]


def _apply_plotly_theme(fig: go.Figure, title: str, height: int = 390) -> go.Figure:
    """Apply consistent Sapphire IQ / BlinkIT styling to Plotly figures."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=NAVY_DARK, family="Inter, sans-serif")),
        height=height,
        margin=dict(l=20, r=20, t=50, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(248,250,252,0.7)",
        font=dict(color="#1E293B", family="Inter, sans-serif", size=12),
        hoverlabel=dict(bgcolor=NAVY_DARK, font_color="#FFFFFF", font_size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", linecolor="#CBD5E1")
    return fig


def plot_sales_by_item_type(cat_df: pd.DataFrame, top_n: int | None = None, title: str = "Total Sales by Item Type") -> go.Figure:
    """Horizontal bar chart of sales by product category."""
    data = cat_df.head(top_n) if top_n else cat_df
    data = data.sort_values("Total Sales", ascending=True)
    fig = px.bar(
        data,
        x="Total Sales",
        y="Item Type",
        orientation="h",
        color="Total Sales",
        color_continuous_scale=["#94A3B8", "#1D3557", "#0C831F"],
        text=data["Total Sales"].map(lambda v: f"${v:,.0f}"),
        hover_data={
            "Total Sales": ":$,.2f",
            "Average Sales": ":$,.2f",
            "Item Records": ":,",
            "Average Rating": ":.2f",
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    return _apply_plotly_theme(fig, title, height=max(360, 26 * len(data) + 90))


def plot_sales_by_dimension_bar(
    summary_df: pd.DataFrame,
    dim_col: str,
    title: str,
    color_col: str = "Total Sales",
) -> go.Figure:
    """Clean vertical bar chart for Outlet Type, Location, or Size comparisons."""
    fig = px.bar(
        summary_df,
        x=dim_col,
        y="Total Sales",
        color=dim_col,
        color_discrete_sequence=BLINKIT_PALETTE,
        text=summary_df["Total Sales"].map(lambda v: f"${v:,.0f}"),
        hover_data={
            "Total Sales": ":$,.2f",
            "Average Sales": ":$,.2f",
            "Sales Share %": ":.2f",
            "Item Records": ":,",
            "Average Rating": ":.2f",
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(showlegend=False)
    return _apply_plotly_theme(fig, title, height=380)


def plot_donut_share(summary_df: pd.DataFrame, names_col: str, values_col: str, title: str) -> go.Figure:
    """Donut chart for Fat Content or Outlet Location share."""
    fig = px.pie(
        summary_df,
        names=names_col,
        values=values_col,
        hole=0.56,
        color_discrete_sequence=[BLINKIT_GREEN, NAVY_DARK, "#2A9D8F", BLINKIT_GOLD],
    )
    fig.update_traces(
        textposition="outside",
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Sales: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
    )
    return _apply_plotly_theme(fig, title, height=380)


def plot_sales_distribution(df: pd.DataFrame, title: str = "Distribution of Item Sales") -> go.Figure:
    """Interactive histogram with marginal box plot for Sales distribution."""
    fig = px.histogram(
        df,
        x="Sales",
        nbins=40,
        marginal="box",
        color_discrete_sequence=[BLINKIT_GREEN],
        opacity=0.88,
    )
    fig.update_layout(xaxis_title="Sales ($)", yaxis_title="Record Count")
    return _apply_plotly_theme(fig, title, height=390)


def plot_scatter_driver(
    df: pd.DataFrame,
    x_col: str,
    title: str,
    color_col: str = "Outlet Type",
) -> go.Figure:
    """Interactive scatter plot of a numeric feature versus Sales."""
    plot_df = df if len(df) <= 3000 else df.sample(3000, random_state=42)
    fig = px.scatter(
        plot_df,
        x=x_col,
        y="Sales",
        color=color_col,
        color_discrete_sequence=BLINKIT_PALETTE,
        opacity=0.62,
        hover_data=["Item Identifier", "Item Type", "Outlet Identifier", "Rating"],
    )
    # Add ordinary least squares trend line via numpy
    clean_xy = df[[x_col, "Sales"]].dropna()
    if len(clean_xy) > 2 and clean_xy[x_col].nunique() > 1:
        slope, intercept = np.polyfit(clean_xy[x_col], clean_xy["Sales"], 1)
        x_vals = np.linspace(clean_xy[x_col].min(), clean_xy[x_col].max(), 100)
        y_vals = slope * x_vals + intercept
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="lines",
                name="Linear Trend",
                line=dict(color=NAVY_DARK, width=2.5, dash="dash"),
            )
        )
    return _apply_plotly_theme(fig, title, height=400)


def plot_outlet_performance(outlet_df: pd.DataFrame) -> go.Figure:
    """Bar + marker chart for Outlet Identifier performance."""
    sorted_df = outlet_df.sort_values("Total Sales", ascending=True)
    fig = px.bar(
        sorted_df,
        x="Total Sales",
        y="Outlet Identifier",
        color="Outlet Type",
        orientation="h",
        color_discrete_sequence=BLINKIT_PALETTE,
        text=sorted_df["Total Sales"].map(lambda v: f"${v:,.0f}"),
        hover_data=["Location Type", "Est. Year", "Average Sales", "Item Records", "Average Rating"],
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return _apply_plotly_theme(fig, "Total Sales by Outlet Identifier", height=430)


def plot_establishment_trend(year_df: pd.DataFrame) -> go.Figure:
    """Combined bar & line trend across Outlet Establishment Years."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=year_df["Outlet Establishment Year"].astype(str),
            y=year_df["Total Sales"],
            name="Total Sales ($)",
            marker_color=BLINKIT_GREEN,
            text=year_df["Total Sales"].map(lambda v: f"${v:,.0f}"),
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=year_df["Outlet Establishment Year"].astype(str),
            y=year_df["Average Sales"],
            name="Avg Sales ($)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color=NAVY_DARK, width=3),
            marker=dict(size=8, color=BLINKIT_GOLD, line=dict(color=NAVY_DARK, width=1.5)),
        )
    )
    fig.update_layout(
        yaxis=dict(title="Total Sales ($)"),
        yaxis2=dict(title="Average Sales ($)", overlaying="y", side="right", showgrid=False),
        xaxis=dict(title="Outlet Establishment Year"),
    )
    return _apply_plotly_theme(fig, "Sales Performance by Outlet Establishment Year", height=400)


def plot_correlation_heatmap(corr_df: pd.DataFrame) -> go.Figure:
    """Interactive Plotly correlation heatmap."""
    fig = px.imshow(
        corr_df,
        text_auto=".3f",
        color_continuous_scale=[[0.0, "#1D3557"], [0.5, "#F8FAFC"], [1.0, "#0C831F"]],
        zmin=-1,
        zmax=1,
        aspect="auto",
    )
    return _apply_plotly_theme(fig, "Correlation Matrix (Pearson r)", height=420)


def plot_rating_analysis(df: pd.DataFrame) -> go.Figure:
    """Interactive box plot comparing Sales across Rating buckets."""
    temp = df.copy()
    temp["Rating Band"] = pd.cut(
        temp["Rating"],
        bins=[0, 2.0, 3.0, 4.0, 5.0],
        labels=["1.0 - 2.0", "2.1 - 3.0", "3.1 - 4.0", "4.1 - 5.0"],
        include_lowest=True,
    ).astype(str)
    order = ["1.0 - 2.0", "2.1 - 3.0", "3.1 - 4.0", "4.1 - 5.0"]
    fig = px.box(
        temp,
        x="Rating Band",
        y="Sales",
        color="Rating Band",
        category_orders={"Rating Band": order},
        color_discrete_sequence=[NAVY_MID, "#457B9D", "#2A9D8F", BLINKIT_GREEN],
    )
    fig.update_layout(showlegend=False, xaxis_title="Customer Rating Band", yaxis_title="Sales ($)")
    return _apply_plotly_theme(fig, "Sales Distribution by Customer Rating Band", height=390)


def plot_quartile_comparison(quartile_df: pd.DataFrame) -> go.Figure:
    """Grouped comparison of High vs Mid vs Low performing tiers."""
    fig = px.bar(
        quartile_df,
        x="Performance Tier",
        y="Average Sales",
        color="Performance Tier",
        color_discrete_sequence=[BLINKIT_GREEN, NAVY_MID, "#94A3B8"],
        text=quartile_df["Average Sales"].map(lambda v: f"${v:,.2f}"),
        hover_data=["Records", "Total Sales", "Avg Visibility", "Avg Weight", "Avg Rating"],
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(showlegend=False)
    return _apply_plotly_theme(fig, "High vs. Mid vs. Low Performers (Average Sales)", height=380)


def build_seaborn_statistical_figure(df: pd.DataFrame) -> plt.Figure:
    """Create a Matplotlib + Seaborn 2-panel statistical figure (Heatmap + Sales KDE)."""
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), dpi=130)

    num_cols = ["Sales", "Item Visibility", "Item Weight", "Rating", "Outlet Establishment Year"]
    corr = df[[c for c in num_cols if c in df.columns]].corr()
    sns.heatmap(
        corr,
        annot=True,
        fmt=".3f",
        cmap="YlGnBu",
        vmin=-1,
        vmax=1,
        linewidths=0.5,
        ax=axes[0],
    )
    axes[0].set_title("Seaborn Correlation Heatmap", fontsize=11, fontweight="bold", color=NAVY_DARK)

    sns.histplot(df["Sales"], kde=True, bins=30, color=BLINKIT_GREEN, ax=axes[1])
    axes[1].axvline(df["Sales"].mean(), color=NAVY_DARK, linestyle="--", linewidth=1.8, label=f"Mean: ${df['Sales'].mean():.2f}")
    axes[1].axvline(df["Sales"].median(), color="#D97706", linestyle=":", linewidth=1.8, label=f"Median: ${df['Sales'].median():.2f}")
    axes[1].set_title("Sales Distribution & KDE Curve", fontsize=11, fontweight="bold", color=NAVY_DARK)
    axes[1].set_xlabel("Sales ($)")
    axes[1].legend()

    plt.tight_layout()
    return fig


def figure_to_png_bytes(fig: plt.Figure) -> bytes:
    """Serialize a Matplotlib figure to PNG bytes and close it cleanly."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()

