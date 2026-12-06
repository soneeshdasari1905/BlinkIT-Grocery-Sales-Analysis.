"""Automated tests for data pipeline, analytics, reporting, and all 6 Streamlit pages."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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


def test_load_and_clean_pipeline() -> None:
    raw_df, metadata = load_grocery_data()
    assert raw_df.shape == (8523, 12)
    assert metadata["rows"] == 8523

    cleaned_df, report = clean_grocery_data(raw_df)
    assert cleaned_df.shape == (8523, 12)
    assert int(cleaned_df.isnull().sum().sum()) == 0
    assert set(cleaned_df["Item Fat Content"].unique()) == {"Low Fat", "Regular"}
    assert report["imputation_breakdown"]["total_missing"] == 1463
    assert not report["iqr_outliers"].empty


def test_missing_file_error_handling() -> None:
    with pytest.raises(DatasetValidationError):
        load_grocery_data(PROJECT_ROOT / "data" / "nonexistent_file.xlsx")


def test_analysis_and_visualizations() -> None:
    raw_df, _ = load_grocery_data()
    df, report = clean_grocery_data(raw_df)

    kpis = compute_kpis(df)
    assert kpis["total_records"] == 8523
    assert kpis["unique_products"] == 1559
    assert kpis["total_outlets"] == 10
    assert kpis["total_sales"] > 0

    cat_df = groupby_sales_summary(df, "Item Type")
    outlet_df = outlet_performance_summary(df)
    year_df = establishment_year_summary(df)
    corr = correlation_analysis(df)
    perf = high_vs_low_performers(df)
    insights = generate_business_insights(df, report)

    assert len(cat_df) == 16
    assert len(outlet_df) == 10
    assert len(year_df) == 9
    assert not corr["sales_drivers"].empty
    assert not perf["quartile_comparison"].empty
    assert len(insights["key_findings"]) >= 4
    assert len(insights["recommendations"]) >= 4

    # Verify all charts build cleanly
    assert plot_sales_by_item_type(cat_df) is not None
    assert plot_sales_by_dimension_bar(groupby_sales_summary(df, "Outlet Type"), "Outlet Type", "Test") is not None
    assert plot_donut_share(groupby_sales_summary(df, "Item Fat Content"), "Item Fat Content", "Total Sales", "Test") is not None
    assert plot_sales_distribution(df) is not None
    assert plot_scatter_driver(df, "Item Visibility", "Vis") is not None
    assert plot_outlet_performance(outlet_df) is not None
    assert plot_establishment_trend(year_df) is not None
    assert plot_correlation_heatmap(corr["pearson"]) is not None
    assert plot_rating_analysis(df) is not None
    assert plot_quartile_comparison(perf["quartile_comparison"]) is not None

    png = figure_to_png_bytes(build_seaborn_statistical_figure(df))
    assert len(png) > 1000

    md = build_analytical_summary_markdown(df, report, insights)
    assert "BlinkIT Grocery Sales Analysis" in md

    pdf_bytes = build_pdf_report(df, report, insights)
    assert pdf_bytes.startswith(b"%PDF")


@pytest.mark.parametrize(
    "page_name",
    [
        "Executive Overview",
        "Product Analytics",
        "Outlet Analytics",
        "Data Quality",
        "Advanced Analytics",
        "Business Insights",
    ],
)
def test_streamlit_pages_render_without_errors(page_name: str) -> None:
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception, f"Initial load exception: {at.exception}"

    at.sidebar.radio[0].set_value(page_name).run()
    assert not at.exception, f"Exception on page '{page_name}': {at.exception}"
    assert len(at.error) == 0


def test_streamlit_filters_and_reset() -> None:
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    # Narrow Item Fat Content filter to 'Low Fat' only
    fat_ms = [m for m in at.sidebar.multiselect if m.label == "Item Fat Content"][0]
    fat_ms.select("Low Fat").unselect("Regular").run()
    assert not at.exception

    # Click Reset Filters button
    reset_btn = [b for b in at.sidebar.button if b.label == "Reset Filters"][0]
    reset_btn.click().run()
    assert not at.exception
    fat_ms_after = [m for m in at.sidebar.multiselect if m.label == "Item Fat Content"][0]
    assert set(fat_ms_after.value) == {"Low Fat", "Regular"}

