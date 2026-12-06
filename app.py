"""Sapphire IQ | BlinkIT Grocery Sales Analytics Dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.analysis import (
    compute_kpis,
    correlation_analysis,
    establishment_year_summary,
    generate_business_insights,
    groupby_sales_summary,
    high_vs_low_performers,
    outlet_performance_summary,
)
from modules.data_cleaning import clean_grocery_data
from modules.data_loader import DatasetValidationError, load_grocery_data
from modules.reporting import build_analytical_summary_markdown, build_pdf_report
from modules.visualizations import (
    BLINKIT_GREEN,
    NAVY_DARK,
    build_seaborn_statistical_figure,
    figure_to_png_bytes,
    plot_correlation_heatmap,
    plot_donut_share,
    plot_establishment_trend,
    plot_outlet_performance,
    plot_quartile_comparison,
    plot_rating_analysis,
    plot_sales_by_dimension_bar,
    plot_sales_by_item_type,
    plot_sales_distribution,
    plot_scatter_driver,
)

BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "style.css"

PAGES = [
    "Executive Overview",
    "Product Analytics",
    "Outlet Analytics",
    "Data Quality",
    "Advanced Analytics",
    "Business Insights",
]


def load_custom_css() -> None:
    """Inject custom CSS theme from assets/style.css."""
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def prepare_dataset(file_bytes: bytes | None, file_name: str) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, Any]]:
    """Load and clean the dataset with caching for fast filter interactions."""
    if file_bytes is not None:
        from io import BytesIO

        buf = BytesIO(file_bytes)
        buf.name = file_name
        raw_df, metadata = load_grocery_data(buf)
    else:
        raw_df, metadata = load_grocery_data()
    cleaned_df, quality_report = clean_grocery_data(raw_df)
    return raw_df, cleaned_df, metadata, quality_report


def render_kpi_card(label: str, value: str, delta: str, accent_class: str = "") -> None:
    """Render a styled HTML KPI card."""
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str) -> None:
    """Render a styled section heading."""
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)


def render_hero_banner(page_title: str, metadata: dict[str, Any], active_rows: int, total_rows: int) -> None:
    """Render top Sapphire IQ executive header banner."""
    filter_badge = (
        f"Showing {active_rows:,} of {total_rows:,} records"
        if active_rows != total_rows
        else f"Full Dataset: {total_rows:,} records"
    )
    st.markdown(
        f"""
        <div class="hero-banner">
            <div>
                <h1 class="hero-title">BlinkIT Grocery Sales Analytics</h1>
                <p class="hero-subtitle">Sapphire IQ Business Intelligence Suite &bull; {page_title} &bull; Source: {metadata['source_name']}</p>
            </div>
            <div class="hero-badge">{filter_badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_filter_state(df: pd.DataFrame) -> dict[str, list[Any]]:
    """Return default filter options derived from the dataset."""
    return {
        "f_item_type": sorted(df["Item Type"].unique().tolist()),
        "f_fat": sorted(df["Item Fat Content"].unique().tolist()),
        "f_outlet_type": sorted(df["Outlet Type"].unique().tolist()),
        "f_outlet_size": sorted(df["Outlet Size"].unique().tolist()),
        "f_location": sorted(df["Outlet Location Type"].unique().tolist()),
        "f_year": sorted(df["Outlet Establishment Year"].unique().tolist()),
    }


def reset_filters_callback(defaults: dict[str, list[Any]]) -> None:
    """Reset all sidebar filter session keys back to full dataset values."""
    for key, val in defaults.items():
        st.session_state[key] = val


def render_filter_controls(df: pd.DataFrame) -> pd.DataFrame:
    """Render global multi-select filters in the sidebar and filter the DataFrame."""
    defaults = init_filter_state(df)
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    with st.sidebar:
        st.markdown("---")
        st.markdown("### Global Filters")
        st.button(
            "Reset Filters",
            on_click=reset_filters_callback,
            args=(defaults,),
            help="Restore all filters to include the entire dataset",
        )

        sel_item_types = st.multiselect("Item Type", options=defaults["f_item_type"], key="f_item_type")
        sel_fat = st.multiselect("Item Fat Content", options=defaults["f_fat"], key="f_fat")
        sel_outlet_types = st.multiselect("Outlet Type", options=defaults["f_outlet_type"], key="f_outlet_type")
        sel_outlet_sizes = st.multiselect("Outlet Size", options=defaults["f_outlet_size"], key="f_outlet_size")
        sel_locations = st.multiselect("Outlet Location Type", options=defaults["f_location"], key="f_location")
        sel_years = st.multiselect("Outlet Establishment Year", options=defaults["f_year"], key="f_year")

    mask = (
        df["Item Type"].isin(sel_item_types)
        & df["Item Fat Content"].isin(sel_fat)
        & df["Outlet Type"].isin(sel_outlet_types)
        & df["Outlet Size"].isin(sel_outlet_sizes)
        & df["Outlet Location Type"].isin(sel_locations)
        & df["Outlet Establishment Year"].isin(sel_years)
    )
    return df.loc[mask].copy()


def render_kpis_row(df: pd.DataFrame) -> None:
    """Render the 5 primary KPI cards."""
    kpis = compute_kpis(df)
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("Total Sales", f"${kpis['total_sales']:,.2f}", f"{kpis['total_records']:,} item records")
    with c2:
        render_kpi_card("Average Sales", f"${kpis['avg_sales']:,.2f}", f"Median: ${kpis['median_sales']:,.2f}", "navy-accent")
    with c3:
        render_kpi_card("Total Products", f"{kpis['unique_products']:,}", "Unique Item Identifiers")
    with c4:
        render_kpi_card("Total Outlets", f"{kpis['total_outlets']:,}", "Active BlinkIT Stores", "navy-accent")
    with c5:
        render_kpi_card("Avg Customer Rating", f"{kpis['avg_rating']:.2f} / 5.0", "Customer Satisfaction", "gold-accent")


def page_executive_overview(df: pd.DataFrame) -> None:
    """Render Page 1: Executive Overview."""
    render_kpis_row(df)

    cat_df = groupby_sales_summary(df, "Item Type")
    outlet_type_df = groupby_sales_summary(df, "Outlet Type")
    loc_df = groupby_sales_summary(df, "Outlet Location Type")
    fat_df = groupby_sales_summary(df, "Item Fat Content")

    col1, col2 = st.columns([1.15, 1])
    with col1:
        render_section_header("Sales by Item Type")
        st.plotly_chart(plot_sales_by_item_type(cat_df, title="Total Sales Across Product Categories"), width="stretch")
    with col2:
        render_section_header("Sales by Outlet Type")
        st.plotly_chart(
            plot_sales_by_dimension_bar(outlet_type_df, "Outlet Type", "Total Sales by Outlet Type"),
            width="stretch",
        )

    col3, col4 = st.columns(2)
    with col3:
        render_section_header("Sales by Outlet Location")
        st.plotly_chart(
            plot_sales_by_dimension_bar(loc_df, "Outlet Location Type", "Total Sales by Location Tier"),
            width="stretch",
        )
    with col4:
        render_section_header("Sales by Fat Content")
        st.plotly_chart(
            plot_donut_share(fat_df, "Item Fat Content", "Total Sales", "Revenue Share by Fat Content"),
            width="stretch",
        )

    render_section_header("Dataset Preview (Filtered)")
    with st.expander("Explore filtered records and download CSV", expanded=False):
        st.dataframe(df.head(100), width="stretch", hide_index=True)
        st.download_button(
            "Download Filtered Dataset (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="blinkit_filtered_data.csv",
            mime="text/csv",
        )


def page_product_analytics(df: pd.DataFrame) -> None:
    """Render Page 2: Product Analytics."""
    render_kpis_row(df)
    cat_df = groupby_sales_summary(df, "Item Type")

    c1, c2 = st.columns([1.1, 1])
    with c1:
        render_section_header("Top 10 Product Categories")
        st.plotly_chart(
            plot_sales_by_item_type(cat_df, top_n=10, title="Top 10 Product Categories by Total Sales"),
            width="stretch",
        )
    with c2:
        render_section_header("Sales Distribution")
        st.plotly_chart(plot_sales_distribution(df, "Item Sales Distribution & Box Plot"), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        render_section_header("Fat Content Analysis by Category")
        fat_cat = df.groupby(["Item Type", "Item Fat Content"], as_index=False)["Sales"].sum()
        fig_fat = px.bar(
            fat_cat,
            x="Item Type",
            y="Sales",
            color="Item Fat Content",
            barmode="group",
            color_discrete_sequence=[BLINKIT_GREEN, NAVY_DARK],
            title="Low Fat vs. Regular Sales by Category",
        )
        fig_fat.update_layout(height=400, xaxis_tickangle=-35, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_fat, width="stretch")
    with c4:
        render_section_header("Item Visibility Analysis")
        fig_vis = px.histogram(
            df,
            x="Item Visibility",
            nbins=35,
            color="Item Fat Content",
            color_discrete_sequence=[BLINKIT_GREEN, NAVY_DARK],
            title="Distribution of Item Visibility",
        )
        fig_vis.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_vis, width="stretch")

    c5, c6 = st.columns(2)
    with c5:
        render_section_header("Item Weight Analysis")
        fig_wt = px.histogram(
            df,
            x="Item Weight",
            nbins=30,
            marginal="box",
            color_discrete_sequence=[NAVY_DARK],
            title="Item Weight Distribution (After Imputation)",
        )
        fig_wt.update_layout(height=390, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_wt, width="stretch")
    with c6:
        render_section_header("Product Category Performance Table")
        st.dataframe(
            cat_df.style.format(
                {
                    "Total Sales": "${:,.2f}",
                    "Average Sales": "${:,.2f}",
                    "Median Sales": "${:,.2f}",
                    "Sales Share %": "{:.2f}%",
                    "Average Rating": "{:.2f}",
                    "Avg Visibility": "{:.4f}",
                    "Avg Weight": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
            height=390,
        )


def page_outlet_analytics(df: pd.DataFrame) -> None:
    """Render Page 3: Outlet Analytics."""
    render_kpis_row(df)

    outlet_df = outlet_performance_summary(df)
    size_df = groupby_sales_summary(df, "Outlet Size")
    loc_df = groupby_sales_summary(df, "Outlet Location Type")
    type_df = groupby_sales_summary(df, "Outlet Type")
    year_df = establishment_year_summary(df)

    c1, c2 = st.columns([1.2, 1])
    with c1:
        render_section_header("Outlet Performance Ranking")
        st.plotly_chart(plot_outlet_performance(outlet_df), width="stretch")
    with c2:
        render_section_header("Outlet Type Sales Comparison")
        st.plotly_chart(
            plot_sales_by_dimension_bar(type_df, "Outlet Type", "Sales by Outlet Type"),
            width="stretch",
        )

    c3, c4 = st.columns(2)
    with c3:
        render_section_header("Outlet Size Comparison")
        st.plotly_chart(
            plot_sales_by_dimension_bar(size_df, "Outlet Size", "Total Sales by Outlet Size"),
            width="stretch",
        )
    with c4:
        render_section_header("Outlet Location Comparison")
        st.plotly_chart(
            plot_donut_share(loc_df, "Outlet Location Type", "Total Sales", "Sales Share by Outlet Location Tier"),
            width="stretch",
        )

    render_section_header("Outlet Establishment Year Analysis")
    st.plotly_chart(plot_establishment_trend(year_df), width="stretch")

    render_section_header("Detailed Outlet Performance Metrics")
    st.dataframe(
        outlet_df.style.format(
            {
                "Total Sales": "${:,.2f}",
                "Average Sales": "${:,.2f}",
                "Sales Share %": "{:.2f}%",
                "Average Rating": "{:.2f}",
            }
        ),
        width="stretch",
        hide_index=True,
    )


def page_data_quality(
    raw_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    metadata: dict[str, Any],
    quality_report: dict[str, Any],
) -> None:
    """Render Page 4: Data Quality & Cleaning Audit (always reflects full dataset)."""
    st.info(
        "Data Quality & Cleaning diagnostics reflect the complete uploaded Excel dataset "
        f"({metadata['source_name']}) before and after standardization."
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Original Records", f"{quality_report['before_shape'][0]:,}", f"{quality_report['before_shape'][1]} Columns")
    with c2:
        render_kpi_card(
            "Missing Values Resolved",
            f"{quality_report['imputation_breakdown']['total_missing']:,}",
            "0 missing after cleaning",
            "navy-accent",
        )
    with c3:
        render_kpi_card("Duplicate Rows", f"{quality_report['before_duplicates']}", "Exact row duplicates")
    with c4:
        render_kpi_card(
            "Zero Visibility Rows",
            f"{quality_report['before_zero_visibility']:,}",
            "Flagged & retained (not deleted)",
            "gold-accent",
        )

    render_section_header("Before-Cleaning vs. After-Cleaning Summary")
    st.dataframe(quality_report["before_after_comparison"], width="stretch", hide_index=True)

    col_a, col_b = st.columns(2)
    with col_a:
        render_section_header("Missing Value Report (Before Cleaning)")
        st.dataframe(quality_report["before_missing"], width="stretch", hide_index=True)
    with col_b:
        render_section_header("Missing Value Report (After Cleaning)")
        st.dataframe(quality_report["after_missing"], width="stretch", hide_index=True)

    col_c, col_d = st.columns(2)
    with col_c:
        render_section_header("Item Fat Content Standardization")
        before_fat = pd.DataFrame(
            list(quality_report["before_fat_counts"].items()),
            columns=["Raw Label", "Before Count"],
        )
        after_fat = pd.DataFrame(
            list(quality_report["after_fat_counts"].items()),
            columns=["Standardized Label", "After Count"],
        )
        st.dataframe(before_fat, width="stretch", hide_index=True)
        st.dataframe(after_fat, width="stretch", hide_index=True)
    with col_d:
        render_section_header("Cleaning Pipeline Actions")
        st.dataframe(pd.DataFrame(quality_report["cleaning_actions"]), width="stretch", hide_index=True)

    render_section_header("Outlier Analysis (1.5 x IQR Method)")
    st.caption(
        "Records outside [Q1 - 1.5*IQR, Q3 + 1.5*IQR] are flagged for transparency and retained in the cleaned dataset "
        "without automatic deletion. Note: Rating values cluster tightly around 4.0-4.2 (IQR = 0.2), so valid ratings "
        "below 3.7 or above 4.5 appear as statistical IQR flags."
    )
    st.dataframe(quality_report["iqr_outliers"], width="stretch", hide_index=True)

    col_e, col_f = st.columns(2)
    with col_e:
        render_section_header("Before-Cleaning Numeric Statistics")
        st.dataframe(quality_report["before_numeric_stats"], width="stretch")
    with col_f:
        render_section_header("After-Cleaning Numeric Statistics")
        st.dataframe(quality_report["after_numeric_stats"], width="stretch")

    render_section_header("Cleaned Dataset Preview & Export")
    st.dataframe(cleaned_df.head(50), width="stretch", hide_index=True)
    st.download_button(
        "Download Full Cleaned Dataset (CSV)",
        data=cleaned_df.to_csv(index=False).encode("utf-8"),
        file_name="blinkit_cleaned_data.csv",
        mime="text/csv",
    )


def page_advanced_analytics(df: pd.DataFrame) -> None:
    """Render Page 5: Advanced Analytics & Sales Drivers."""
    render_kpis_row(df)
    corr_res = correlation_analysis(df)
    perf_res = high_vs_low_performers(df)

    c1, c2 = st.columns([1.05, 1])
    with c1:
        render_section_header("Correlation Heatmap (Interactive)")
        st.plotly_chart(plot_correlation_heatmap(corr_res["pearson"]), width="stretch")
    with c2:
        render_section_header("Sales Driver Correlations (Pearson & Spearman)")
        st.dataframe(corr_res["sales_drivers"], width="stretch", hide_index=True)
        st.warning(
            "Interpretation Note: Correlation measures statistical association only and does NOT imply causation. "
            "Near-zero coefficients indicate that unit sales are not linearly driven by item weight, rating, or visibility alone."
        )

    render_section_header("Seaborn / Matplotlib Statistical Diagnostics")
    with st.spinner("Rendering statistical diagnostics..."):
        stat_fig = build_seaborn_statistical_figure(df)
        st.image(figure_to_png_bytes(stat_fig), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        render_section_header("Sales Distribution")
        st.plotly_chart(plot_sales_distribution(df, "Sales Histogram & Box Summary"), width="stretch")
    with c4:
        render_section_header("Rating vs. Sales Analysis")
        st.plotly_chart(plot_rating_analysis(df), width="stretch")

    c5, c6 = st.columns(2)
    with c5:
        render_section_header("Item Visibility vs. Sales")
        st.plotly_chart(plot_scatter_driver(df, "Item Visibility", "Item Visibility vs. Sales"), width="stretch")
    with c6:
        render_section_header("Item Weight vs. Sales")
        st.plotly_chart(plot_scatter_driver(df, "Item Weight", "Item Weight vs. Sales"), width="stretch")

    render_section_header("High-Performing vs. Low-Performing Comparison")
    q_col1, q_col2 = st.columns([1, 1.15])
    with q_col1:
        st.plotly_chart(plot_quartile_comparison(perf_res["quartile_comparison"]), width="stretch")
    with q_col2:
        st.dataframe(
            perf_res["quartile_comparison"].style.format(
                {
                    "Total Sales": "${:,.2f}",
                    "Average Sales": "${:,.2f}",
                    "Avg Visibility": "{:.4f}",
                    "Avg Weight": "{:.2f}",
                    "Avg Rating": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    b1, b2 = st.columns(2)
    with b1:
        render_section_header("Top 5 vs. Bottom 5 Categories (Total Sales)")
        st.markdown("**Top 5 Categories**")
        st.dataframe(
            perf_res["top_categories"][["Item Type", "Total Sales", "Average Sales", "Sales Share %", "Average Rating"]],
            width="stretch",
            hide_index=True,
        )
        st.markdown("**Bottom 5 Categories**")
        st.dataframe(
            perf_res["bottom_categories"][["Item Type", "Total Sales", "Average Sales", "Sales Share %", "Average Rating"]],
            width="stretch",
            hide_index=True,
        )
    with b2:
        render_section_header("Top 5 vs. Bottom 5 Outlets (Total Sales)")
        st.markdown("**Top 5 Outlets**")
        st.dataframe(
            perf_res["top_outlets"][["Outlet Identifier", "Outlet Type", "Location Type", "Total Sales", "Average Sales"]],
            width="stretch",
            hide_index=True,
        )
        st.markdown("**Bottom 5 Outlets**")
        st.dataframe(
            perf_res["bottom_outlets"][["Outlet Identifier", "Outlet Type", "Location Type", "Total Sales", "Average Sales"]],
            width="stretch",
            hide_index=True,
        )


def page_business_insights(df: pd.DataFrame, quality_report: dict[str, Any]) -> None:
    """Render Page 6: Business Insights & Decision Support."""
    render_kpis_row(df)
    insights = generate_business_insights(df, quality_report)

    render_section_header("Export Analytical Reports")
    d1, d2, d3 = st.columns(3)
    summary_md = build_analytical_summary_markdown(df, quality_report, insights)
    with d1:
        st.download_button(
            "Download Executive Summary (.md)",
            data=summary_md.encode("utf-8"),
            file_name="blinkit_executive_summary.md",
            mime="text/markdown",
            width="stretch",
        )
    with d2:
        cat_csv = groupby_sales_summary(df, "Item Type").to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Category Summary (.csv)",
            data=cat_csv,
            file_name="blinkit_category_summary.csv",
            mime="text/csv",
            width="stretch",
        )
    with d3:
        with st.spinner("Preparing PDF report..."):
            pdf_bytes = build_pdf_report(df, quality_report, insights)
        st.download_button(
            "Download Executive Report (.pdf)",
            data=pdf_bytes,
            file_name="Sapphire_IQ_BlinkIT_Sales_Report.pdf",
            mime="application/pdf",
            width="stretch",
        )

    render_section_header("Key Analytical Findings")
    for item in insights["key_findings"]:
        st.markdown(
            f"""
            <div class="insight-card navy">
                <div class="insight-title">{item['title']}</div>
                <p class="insight-body">{item['detail']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c1, c2 = st.columns(2)
    with c1:
        render_section_header("Top-Performing Categories")
        st.dataframe(
            insights["top_categories"][["Item Type", "Total Sales", "Average Sales", "Sales Share %", "Average Rating"]],
            width="stretch",
            hide_index=True,
        )
    with c2:
        render_section_header("Best-Performing Outlets")
        st.dataframe(
            insights["best_outlets"][["Outlet Identifier", "Outlet Type", "Location Type", "Total Sales", "Sales Share %"]],
            width="stretch",
            hide_index=True,
        )

    render_section_header("Areas Requiring Improvement")
    for area in insights["improvement_areas"]:
        st.markdown(
            f"""
            <div class="insight-card warning">
                <div class="insight-title">{area['title']}</div>
                <p class="insight-body">{area['detail']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_section_header("Actionable Business Recommendations")
    for rec in insights["recommendations"]:
        st.markdown(
            f"""
            <div class="insight-card">
                <div class="insight-title">{rec['title']}</div>
                <p class="insight-body">{rec['detail']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    """Application entrypoint."""
    st.set_page_config(
        page_title="Sapphire IQ | BlinkIT Grocery Sales Analytics",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_custom_css()

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">Sapphire IQ</div>
                <div class="sidebar-brand-sub">BlinkIT Retail Intelligence</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        page = st.radio("Navigation", PAGES, label_visibility="collapsed")
        st.markdown("---")
        st.markdown("### Dataset Source")
        uploaded_file = st.file_uploader(
            "Upload BlinkIT Excel (.xlsx)",
            type=["xlsx"],
            help="Leave empty to use the bundled data/BlinkIT Grocery Data.xlsx file.",
        )

    try:
        with st.spinner("Loading and cleaning BlinkIT Grocery dataset..."):
            file_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
            file_name = uploaded_file.name if uploaded_file is not None else "BlinkIT Grocery Data.xlsx"
            raw_df, cleaned_df, metadata, quality_report = prepare_dataset(file_bytes, file_name)
    except DatasetValidationError as exc:
        st.error(f"Dataset Error: {exc}")
        st.stop()
    except Exception as exc:
        st.error(f"Unexpected error while loading dataset: {exc}")
        st.stop()

    filtered_df = render_filter_controls(cleaned_df)
    render_hero_banner(page, metadata, len(filtered_df), len(cleaned_df))

    if filtered_df.empty and page != "Data Quality":
        st.warning("No records match the current sidebar filter selection. Click 'Reset Filters' in the sidebar.")
        st.stop()

    if page == "Executive Overview":
        page_executive_overview(filtered_df)
    elif page == "Product Analytics":
        page_product_analytics(filtered_df)
    elif page == "Outlet Analytics":
        page_outlet_analytics(filtered_df)
    elif page == "Data Quality":
        page_data_quality(raw_df, cleaned_df, metadata, quality_report)
    elif page == "Advanced Analytics":
        page_advanced_analytics(filtered_df)
    elif page == "Business Insights":
        page_business_insights(filtered_df, quality_report)


if __name__ == "__main__":
    main()
