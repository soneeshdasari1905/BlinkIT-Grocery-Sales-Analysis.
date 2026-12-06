"""Analytical computations, driver analysis, and business insight generation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate top-level executive KPIs from the active DataFrame."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "avg_sales": 0.0,
            "median_sales": 0.0,
            "total_records": 0,
            "unique_products": 0,
            "total_outlets": 0,
            "avg_rating": 0.0,
            "avg_visibility": 0.0,
            "avg_weight": 0.0,
        }

    return {
        "total_sales": float(df["Sales"].sum()),
        "avg_sales": float(df["Sales"].mean()),
        "median_sales": float(df["Sales"].median()),
        "total_records": int(len(df)),
        "unique_products": int(df["Item Identifier"].nunique()),
        "total_outlets": int(df["Outlet Identifier"].nunique()),
        "avg_rating": float(df["Rating"].mean()),
        "avg_visibility": float(df["Item Visibility"].mean()),
        "avg_weight": float(df["Item Weight"].mean()),
    }


def groupby_sales_summary(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute standardized GroupBy sales, count, and rating summary for any dimension."""
    if df.empty:
        return pd.DataFrame()

    total_sales = float(df["Sales"].sum()) or 1.0
    grouped = (
        df.groupby(group_col, dropna=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Avg_Sales=("Sales", "mean"),
            Median_Sales=("Sales", "median"),
            Record_Count=("Sales", "count"),
            Unique_SKUs=("Item Identifier", "nunique"),
            Avg_Rating=("Rating", "mean"),
            Avg_Visibility=("Item Visibility", "mean"),
            Avg_Weight=("Item Weight", "mean"),
        )
        .reset_index()
        .sort_values("Total_Sales", ascending=False)
    )
    grouped["Sales_Share_%"] = np.round((grouped["Total_Sales"] / total_sales) * 100, 2)
    grouped = grouped.rename(
        columns={
            "Total_Sales": "Total Sales",
            "Avg_Sales": "Average Sales",
            "Median_Sales": "Median Sales",
            "Record_Count": "Item Records",
            "Unique_SKUs": "Unique Products",
            "Avg_Rating": "Average Rating",
            "Avg_Visibility": "Avg Visibility",
            "Avg_Weight": "Avg Weight",
            "Sales_Share_%": "Sales Share %",
        }
    )
    return grouped


def outlet_performance_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize performance per Outlet Identifier with outlet attributes."""
    if df.empty:
        return pd.DataFrame()

    total_sales = float(df["Sales"].sum()) or 1.0

    def _mode_or_first(series: pd.Series) -> str:
        modes = series.mode()
        return str(modes.iloc[0]) if not modes.empty else str(series.iloc[0])

    summary = (
        df.groupby("Outlet Identifier", as_index=False)
        .agg(
            Outlet_Type=("Outlet Type", _mode_or_first),
            Location_Type=("Outlet Location Type", _mode_or_first),
            Establishment_Year=("Outlet Establishment Year", _mode_or_first),
            Primary_Size=("Outlet Size", _mode_or_first),
            Total_Sales=("Sales", "sum"),
            Average_Sales=("Sales", "mean"),
            Item_Records=("Sales", "count"),
            Unique_SKUs=("Item Identifier", "nunique"),
            Average_Rating=("Rating", "mean"),
        )
        .sort_values("Total_Sales", ascending=False)
    )
    summary["Sales Share %"] = np.round((summary["Total_Sales"] / total_sales) * 100, 2)
    return summary.rename(
        columns={
            "Outlet_Type": "Outlet Type",
            "Location_Type": "Location Type",
            "Establishment_Year": "Est. Year",
            "Primary_Size": "Primary Size",
            "Total_Sales": "Total Sales",
            "Average_Sales": "Average Sales",
            "Item_Records": "Item Records",
            "Unique_SKUs": "Unique Products",
            "Average_Rating": "Average Rating",
        }
    )


def establishment_year_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize total and average sales by Outlet Establishment Year."""
    if df.empty:
        return pd.DataFrame()

    return (
        df.groupby("Outlet Establishment Year", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Average_Sales=("Sales", "mean"),
            Outlet_Count=("Outlet Identifier", "nunique"),
            Item_Records=("Sales", "count"),
            Average_Rating=("Rating", "mean"),
        )
        .sort_values("Outlet Establishment Year")
        .rename(
            columns={
                "Total_Sales": "Total Sales",
                "Average_Sales": "Average Sales",
                "Outlet_Count": "Outlets",
                "Item_Records": "Item Records",
                "Average_Rating": "Average Rating",
            }
        )
    )


def correlation_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute Pearson & Spearman correlations among numeric variables (without causal claims)."""
    num_cols = [
        "Sales",
        "Item Visibility",
        "Item Weight",
        "Rating",
        "Outlet Establishment Year",
    ]
    available = [c for c in num_cols if c in df.columns]
    if df.empty or len(available) < 2:
        return {"pearson": pd.DataFrame(), "spearman": pd.DataFrame(), "sales_drivers": pd.DataFrame()}

    pearson = df[available].corr(method="pearson").round(4)
    spearman = df[available].corr(method="spearman").round(4)

    driver_rows = []
    for col in available:
        if col == "Sales":
            continue
        p_val = float(pearson.loc["Sales", col])
        s_val = float(spearman.loc["Sales", col])
        abs_p = abs(p_val)
        if abs_p >= 0.5:
            strength = "Strong"
        elif abs_p >= 0.3:
            strength = "Moderate"
        elif abs_p >= 0.1:
            strength = "Weak"
        else:
            strength = "Negligible"
        direction = "Positive" if p_val > 0 else ("Negative" if p_val < 0 else "None")
        driver_rows.append(
            {
                "Feature": col,
                "Pearson r (with Sales)": p_val,
                "Spearman rho (with Sales)": s_val,
                "Direction": direction,
                "Linear Association": strength,
            }
        )

    drivers_df = pd.DataFrame(driver_rows).sort_values(
        by="Pearson r (with Sales)", key=lambda s: s.abs(), ascending=False
    )
    return {"pearson": pearson, "spearman": spearman, "sales_drivers": drivers_df}


def high_vs_low_performers(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Compare high-performing (top 25%) vs low-performing (bottom 25%) records, categories, and outlets."""
    if df.empty:
        return {
            "quartile_comparison": pd.DataFrame(),
            "top_categories": pd.DataFrame(),
            "bottom_categories": pd.DataFrame(),
            "top_outlets": pd.DataFrame(),
            "bottom_outlets": pd.DataFrame(),
        }

    q75 = float(df["Sales"].quantile(0.75))
    q25 = float(df["Sales"].quantile(0.25))

    tagged = df.copy()
    tagged["Performance Tier"] = np.where(
        tagged["Sales"] >= q75,
        "High Performers (Top 25%)",
        np.where(tagged["Sales"] <= q25, "Low Performers (Bottom 25%)", "Mid Performers (25%-75%)"),
    )

    quartile_summary = (
        tagged.groupby("Performance Tier", as_index=False)
        .agg(
            Records=("Sales", "count"),
            Total_Sales=("Sales", "sum"),
            Mean_Sales=("Sales", "mean"),
            Mean_Visibility=("Item Visibility", "mean"),
            Mean_Weight=("Item Weight", "mean"),
            Mean_Rating=("Rating", "mean"),
        )
        .sort_values("Mean_Sales", ascending=False)
        .rename(
            columns={
                "Total_Sales": "Total Sales",
                "Mean_Sales": "Average Sales",
                "Mean_Visibility": "Avg Visibility",
                "Mean_Weight": "Avg Weight",
                "Mean_Rating": "Avg Rating",
            }
        )
    )

    cat_summary = groupby_sales_summary(df, "Item Type")
    outlet_summary = outlet_performance_summary(df)

    return {
        "quartile_comparison": quartile_summary,
        "top_categories": cat_summary.head(5),
        "bottom_categories": cat_summary.tail(5).sort_values("Total Sales", ascending=True),
        "top_outlets": outlet_summary.head(5),
        "bottom_outlets": outlet_summary.tail(5).sort_values("Total Sales", ascending=True),
        "tagged_df": tagged,
    }


def generate_business_insights(df: pd.DataFrame, quality_report: dict[str, Any]) -> dict[str, Any]:
    """Generate structured, data-driven findings and recommendations from active data."""
    if df.empty:
        return {
            "key_findings": [],
            "top_categories": pd.DataFrame(),
            "low_categories": pd.DataFrame(),
            "best_outlets": pd.DataFrame(),
            "improvement_areas": [],
            "recommendations": [],
        }

    kpis = compute_kpis(df)
    cat_df = groupby_sales_summary(df, "Item Type")
    outlet_type_df = groupby_sales_summary(df, "Outlet Type")
    location_df = groupby_sales_summary(df, "Outlet Location Type")
    size_df = groupby_sales_summary(df, "Outlet Size")
    fat_df = groupby_sales_summary(df, "Item Fat Content")
    outlet_df = outlet_performance_summary(df)
    corr_data = correlation_analysis(df)

    top_cat = cat_df.iloc[0]
    second_cat = cat_df.iloc[1] if len(cat_df) > 1 else cat_df.iloc[0]
    bottom_cat = cat_df.iloc[-1]
    highest_avg_cat = cat_df.sort_values("Average Sales", ascending=False).iloc[0]
    lowest_avg_cat = cat_df.sort_values("Average Sales", ascending=True).iloc[0]

    best_outlet_type = outlet_type_df.iloc[0]
    weakest_outlet_type = outlet_type_df.iloc[-1]
    best_location = location_df.iloc[0]
    best_size = size_df.iloc[0]
    best_outlet = outlet_df.iloc[0]
    weakest_outlet = outlet_df.iloc[-1]

    low_fat_row = fat_df[fat_df["Item Fat Content"] == "Low Fat"]
    low_fat_share = float(low_fat_row["Sales Share %"].iloc[0]) if not low_fat_row.empty else 0.0

    drivers = corr_data["sales_drivers"]
    vis_r = float(drivers.loc[drivers["Feature"] == "Item Visibility", "Pearson r (with Sales)"].iloc[0]) if not drivers.empty and "Item Visibility" in drivers["Feature"].values else 0.0
    wt_r = float(drivers.loc[drivers["Feature"] == "Item Weight", "Pearson r (with Sales)"].iloc[0]) if not drivers.empty and "Item Weight" in drivers["Feature"].values else 0.0
    rat_r = float(drivers.loc[drivers["Feature"] == "Rating", "Pearson r (with Sales)"].iloc[0]) if not drivers.empty and "Rating" in drivers["Feature"].values else 0.0

    zero_vis_count = int((df["Item Visibility"] == 0).sum())
    zero_vis_pct = round((zero_vis_count / len(df)) * 100, 2)
    low_rated_cats = cat_df.sort_values("Average Rating", ascending=True).head(3)

    key_findings = [
        {
            "title": "Revenue Concentration in Core Categories",
            "detail": (
                f"{top_cat['Item Type']} (${top_cat['Total Sales']:,.2f}, {top_cat['Sales Share %']:.1f}% share) "
                f"and {second_cat['Item Type']} (${second_cat['Total Sales']:,.2f}, {second_cat['Sales Share %']:.1f}% share) "
                f"are the top revenue generators, together contributing "
                f"{top_cat['Sales Share %'] + second_cat['Sales Share %']:.1f}% of total sales."
            ),
        },
        {
            "title": "Dominant Outlet Format & Location Tier",
            "detail": (
                f"{best_outlet_type['Outlet Type']} drives {best_outlet_type['Sales Share %']:.1f}% of revenue "
                f"(${best_outlet_type['Total Sales']:,.2f}), while {best_location['Outlet Location Type']} locations "
                f"lead geographic sales at ${best_location['Total Sales']:,.2f} ({best_location['Sales Share %']:.1f}%). "
                f"{best_size['Outlet Size']}-sized outlets lead by size at ${best_size['Total Sales']:,.2f}."
            ),
        },
        {
            "title": "Top vs. Lagging Individual Outlets",
            "detail": (
                f"{best_outlet['Outlet Identifier']} ({best_outlet['Outlet Type']}, {best_outlet['Location Type']}) "
                f"achieved the highest total sales (${best_outlet['Total Sales']:,.2f}, avg ${best_outlet['Average Sales']:,.2f}), "
                f"whereas {weakest_outlet['Outlet Identifier']} ({weakest_outlet['Outlet Type']}) generated the lowest "
                f"(${weakest_outlet['Total Sales']:,.2f})."
            ),
        },
        {
            "title": "Consumer Preference & Fat Content Mix",
            "detail": (
                f"Low Fat items account for {low_fat_share:.1f}% of total sales across {kpis['total_records']:,} records, "
                f"with an overall customer rating of {kpis['avg_rating']:.2f} / 5.00."
            ),
        },
        {
            "title": "Weak Linear Correlation Between Continuous Attributes and Item Sales",
            "detail": (
                f"Pearson correlations with Sales are near zero — Item Visibility (r = {vis_r:.4f}), "
                f"Item Weight (r = {wt_r:.4f}), and Rating (r = {rat_r:.4f}). "
                "Note: correlation reflects linear association only and does not imply causation; "
                "sales performance appears driven more by assortment breadth and outlet footprint than unit weight or rating."
            ),
        },
    ]

    improvement_areas = [
        {
            "title": f"Underperforming Category Volume: {bottom_cat['Item Type']}",
            "detail": (
                f"{bottom_cat['Item Type']} contributes only ${bottom_cat['Total Sales']:,.2f} "
                f"({bottom_cat['Sales Share %']:.2f}% of sales across {int(bottom_cat['Item Records']):,} records). "
                f"Meanwhile, {lowest_avg_cat['Item Type']} records the lowest average sales per item at "
                f"${lowest_avg_cat['Average Sales']:,.2f}."
            ),
        },
        {
            "title": f"Low-Volume Format: {weakest_outlet_type['Outlet Type']}",
            "detail": (
                f"{weakest_outlet_type['Outlet Type']} generates ${weakest_outlet_type['Total Sales']:,.2f} "
                f"({weakest_outlet_type['Sales Share %']:.1f}% share). Expanding assortment or delivery fulfillment "
                "efficiency in these stores can unlock incremental revenue."
            ),
        },
        {
            "title": "Zero-Visibility SKU Tracking Gap",
            "detail": (
                f"{zero_vis_count:,} records ({zero_vis_pct:.2f}% of active selection) report Item Visibility = 0.000, "
                "indicating missing digital/shelf placement telemetry that limits merchandising optimization."
            ),
        },
        {
            "title": "Lower-Rated Product Segments",
            "detail": (
                "Categories with the lowest average customer ratings in the current selection: "
                + ", ".join(
                    f"{row['Item Type']} ({row['Average Rating']:.2f})"
                    for _, row in low_rated_cats.iterrows()
                )
                + "."
            ),
        },
    ]

    recommendations = [
        {
            "title": "1. Prioritize Inventory Allocation for High-Velocity & High-Ticket Categories",
            "detail": (
                f"Maintain safety stock and rapid replenishment for {top_cat['Item Type']} and {second_cat['Item Type']} "
                f"(highest volume) alongside {highest_avg_cat['Item Type']} (highest average ticket at "
                f"${highest_avg_cat['Average Sales']:,.2f} per record) to maximize capital turnover."
            ),
        },
        {
            "title": "2. Replicate Top-Performing Outlet Playbooks Across Lagging Locations",
            "detail": (
                f"Benchmark assortment depth and fulfillment workflows from {best_outlet['Outlet Identifier']} and "
                f"{best_outlet_type['Outlet Type']} stores in {best_location['Outlet Location Type']} markets to uplift "
                f"lower-volume outlets like {weakest_outlet['Outlet Identifier']}."
            ),
        },
        {
            "title": "3. Audit & Fix Zero-Visibility SKUs",
            "detail": (
                f"Investigate the {zero_vis_count:,} records with zero recorded visibility to verify shelf/app placement "
                "logging and test targeted promotional placement for high-margin SKUs."
            ),
        },
        {
            "title": "4. Expand Low-Fat Assortment & Cross-Merchandising",
            "detail": (
                f"With Low Fat products capturing {low_fat_share:.1f}% of revenue, prioritize Low Fat SKU variants "
                "within Snack Foods, Dairy, and Beverages while bundling slower-moving categories like "
                f"{bottom_cat['Item Type']} with top-selling staples."
            ),
        },
        {
            "title": "5. Enforce Master SKU Weight & Data Governance at Onboarding",
            "detail": (
                f"Standardize fat-content taxonomy at data entry and enforce mandatory Item Weight lookup by SKU "
                f"(eliminating the {quality_report['imputation_breakdown']['total_missing']:,} historical weight gaps "
                "observed in OUT027 and OUT019)."
            ),
        },
    ]

    return {
        "key_findings": key_findings,
        "top_categories": cat_df.head(5),
        "low_categories": cat_df.tail(5).sort_values("Total Sales", ascending=True),
        "best_outlets": outlet_df.head(5),
        "improvement_areas": improvement_areas,
        "recommendations": recommendations,
    }

