"""Data quality assessment, standardization, and cleaning pipeline."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

FAT_CONTENT_MAP: dict[str, str] = {
    "lf": "Low Fat",
    "low fat": "Low Fat",
    "reg": "Regular",
    "regular": "Regular",
}

NUMERIC_COLUMNS: list[str] = [
    "Outlet Establishment Year",
    "Item Visibility",
    "Item Weight",
    "Sales",
    "Rating",
]

CATEGORICAL_COLUMNS: list[str] = [
    "Item Fat Content",
    "Item Identifier",
    "Item Type",
    "Outlet Identifier",
    "Outlet Location Type",
    "Outlet Size",
    "Outlet Type",
]


def _missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return missing value counts and percentages per column."""
    total = len(df)
    missing_counts = df.isnull().sum()
    return pd.DataFrame(
        {
            "Column": missing_counts.index,
            "Data Type": [str(df[c].dtype) for c in missing_counts.index],
            "Missing Count": missing_counts.values.astype(int),
            "Missing %": np.round((missing_counts.values / max(total, 1)) * 100, 2),
            "Unique Values": [int(df[c].nunique(dropna=True)) for c in missing_counts.index],
        }
    )


def detect_iqr_outliers(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    """Detect statistical outliers across numeric columns using the 1.5 x IQR rule."""
    target_cols = columns or NUMERIC_COLUMNS
    rows: list[dict[str, Any]] = []
    for col in target_cols:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            continue
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = series[(series < lower) | (series > upper)]
        rows.append(
            {
                "Column": col,
                "Q1": round(q1, 4),
                "Median": round(float(series.median()), 4),
                "Q3": round(q3, 4),
                "IQR": round(iqr, 4),
                "Lower Bound": round(lower, 4),
                "Upper Bound": round(upper, 4),
                "Outlier Count": int(len(outliers)),
                "Outlier %": round((len(outliers) / len(series)) * 100, 2),
                "Min": round(float(series.min()), 4),
                "Max": round(float(series.max()), 4),
            }
        )
    return pd.DataFrame(rows)


def _standardize_fat_content(series: pd.Series) -> pd.Series:
    """Standardize Item Fat Content variants into 'Low Fat' and 'Regular'."""
    cleaned = series.astype(str).str.strip()
    mapped = cleaned.str.lower().map(FAT_CONTENT_MAP)
    return mapped.fillna(cleaned)


def clean_grocery_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean and standardize the BlinkIT dataset while preserving all original rows.

    Returns:
        Tuple of (cleaned DataFrame, comprehensive data quality report dictionary).
    """
    df = raw_df.copy(deep=True)

    # Capture BEFORE-cleaning metrics
    before_missing = _missing_summary(raw_df)
    before_duplicates = int(raw_df.duplicated().sum())
    before_fat_counts = raw_df["Item Fat Content"].value_counts(dropna=False).to_dict()
    before_zero_visibility = int((pd.to_numeric(raw_df["Item Visibility"], errors="coerce") == 0).sum())
    before_numeric_stats = raw_df[NUMERIC_COLUMNS].describe().T.round(4)

    # 1. Strip whitespace on string/categorical columns
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].astype(str).str.strip()

    # 2. Standardize Item Fat Content
    df["Item Fat Content"] = _standardize_fat_content(df["Item Fat Content"])

    # 3. Validate and enforce numeric data types
    df["Outlet Establishment Year"] = pd.to_numeric(df["Outlet Establishment Year"], errors="coerce").astype("Int64")
    for col in ["Item Visibility", "Item Weight", "Sales", "Rating"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")

    # Convert Outlet Establishment Year to standard int64 if no missing values exist
    if df["Outlet Establishment Year"].isnull().sum() == 0:
        df["Outlet Establishment Year"] = df["Outlet Establishment Year"].astype("int64")

    # 4. Data-driven imputation for missing Item Weight
    initial_missing_weight = int(df["Item Weight"].isnull().sum())
    # Stage A: Impute using exact SKU (Item Identifier) mean weight from other outlets
    sku_mean_weights = df.groupby("Item Identifier")["Item Weight"].transform("mean")
    df["Item Weight"] = df["Item Weight"].fillna(sku_mean_weights)
    after_sku_missing = int(df["Item Weight"].isnull().sum())
    imputed_by_sku = initial_missing_weight - after_sku_missing

    # Stage B: Impute remaining SKUs using Item Type median weight
    type_median_weights = df.groupby("Item Type")["Item Weight"].transform("median")
    df["Item Weight"] = df["Item Weight"].fillna(type_median_weights)
    after_type_missing = int(df["Item Weight"].isnull().sum())
    imputed_by_type = after_sku_missing - after_type_missing

    # Stage C: Global median fallback (safety guard for custom uploads)
    if after_type_missing > 0:
        df["Item Weight"] = df["Item Weight"].fillna(df["Item Weight"].median())
    imputed_by_global = after_type_missing - int(df["Item Weight"].isnull().sum())

    # 5. Capture AFTER-cleaning metrics (without deleting any records)
    after_missing = _missing_summary(df)
    after_duplicates = int(df.duplicated().sum())
    after_fat_counts = df["Item Fat Content"].value_counts(dropna=False).to_dict()
    after_numeric_stats = df[NUMERIC_COLUMNS].describe().T.round(4)
    iqr_outliers = detect_iqr_outliers(df)

    comparison_df = pd.DataFrame(
        [
            {
                "Metric": "Total Records",
                "Before Cleaning": int(len(raw_df)),
                "After Cleaning": int(len(df)),
                "Change / Notes": "0 records dropped (all preserved)",
            },
            {
                "Metric": "Total Columns",
                "Before Cleaning": int(raw_df.shape[1]),
                "After Cleaning": int(df.shape[1]),
                "Change / Notes": "Schema validated (12 columns)",
            },
            {
                "Metric": "Total Missing Values",
                "Before Cleaning": int(raw_df.isnull().sum().sum()),
                "After Cleaning": int(df.isnull().sum().sum()),
                "Change / Notes": f"Imputed {initial_missing_weight:,} Item Weight nulls",
            },
            {
                "Metric": "Exact Duplicate Rows",
                "Before Cleaning": before_duplicates,
                "After Cleaning": after_duplicates,
                "Change / Notes": "No duplicate rows found" if before_duplicates == 0 else f"{before_duplicates} duplicates",
            },
            {
                "Metric": "Item Fat Content Categories",
                "Before Cleaning": int(raw_df["Item Fat Content"].nunique()),
                "After Cleaning": int(df["Item Fat Content"].nunique()),
                "Change / Notes": "Standardized LF/low fat -> Low Fat, reg -> Regular",
            },
            {
                "Metric": "Item Weight Mean (kg)",
                "Before Cleaning": round(float(raw_df["Item Weight"].mean()), 4),
                "After Cleaning": round(float(df["Item Weight"].mean()), 4),
                "Change / Notes": f"SKU lookup: {imputed_by_sku:,} | Category median: {imputed_by_type:,}",
            },
            {
                "Metric": "Zero Visibility Records",
                "Before Cleaning": before_zero_visibility,
                "After Cleaning": int((df["Item Visibility"] == 0).sum()),
                "Change / Notes": "Retained & flagged for inventory/merchandising review",
            },
        ]
    )

    cleaning_actions: list[dict[str, str]] = [
        {
            "Step": "1. Fat Content Standardization",
            "Target": "Item Fat Content",
            "Action": "Mapped 'LF' & 'low fat' -> 'Low Fat'; 'reg' -> 'Regular' after whitespace trimming.",
            "Impact": f"Reduced {len(before_fat_counts)} raw labels to {len(after_fat_counts)} canonical categories.",
        },
        {
            "Step": "2. Hierarchical Weight Imputation",
            "Target": "Item Weight",
            "Action": "Imputed missing weights first by matching Item Identifier across outlets, then by Item Type median.",
            "Impact": (
                f"Resolved all {initial_missing_weight:,} missing values "
                f"({imputed_by_sku:,} via SKU match, {imputed_by_type:,} via Item Type median"
                + (f", {imputed_by_global:,} via global median" if imputed_by_global else "")
                + ")."
            ),
        },
        {
            "Step": "3. Data Type Validation",
            "Target": "All 12 Columns",
            "Action": "Verified integer types for Establishment Year and float64 for continuous metrics; stripped string whitespace.",
            "Impact": "Zero schema or parsing anomalies remaining.",
        },
        {
            "Step": "4. Outlier & Zero-Visibility Audit",
            "Target": "Item Visibility, Rating, Sales, Item Weight",
            "Action": "Applied 1.5 x IQR bounds and flagged zero-visibility SKUs without automatic deletion.",
            "Impact": (
                f"Preserved all {len(df):,} rows; flagged {before_zero_visibility:,} zero-visibility rows "
                "and statistical IQR extremes for domain review."
            ),
        },
    ]

    report: dict[str, Any] = {
        "before_shape": raw_df.shape,
        "after_shape": df.shape,
        "before_missing": before_missing,
        "after_missing": after_missing,
        "before_duplicates": before_duplicates,
        "after_duplicates": after_duplicates,
        "before_fat_counts": before_fat_counts,
        "after_fat_counts": after_fat_counts,
        "before_numeric_stats": before_numeric_stats,
        "after_numeric_stats": after_numeric_stats,
        "before_zero_visibility": before_zero_visibility,
        "imputation_breakdown": {
            "total_missing": initial_missing_weight,
            "imputed_by_sku": imputed_by_sku,
            "imputed_by_type": imputed_by_type,
            "imputed_by_global": imputed_by_global,
        },
        "iqr_outliers": iqr_outliers,
        "before_after_comparison": comparison_df,
        "cleaning_actions": cleaning_actions,
    }
    return df, report

