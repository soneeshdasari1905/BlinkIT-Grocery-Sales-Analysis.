"""Data loading and validation utilities for BlinkIT Grocery Sales Analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any, BinaryIO

import openpyxl
import pandas as pd

EXPECTED_COLUMNS: list[str] = [
    "Item Fat Content",
    "Item Identifier",
    "Item Type",
    "Outlet Establishment Year",
    "Outlet Identifier",
    "Outlet Location Type",
    "Outlet Size",
    "Outlet Type",
    "Item Visibility",
    "Item Weight",
    "Sales",
    "Rating",
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "BlinkIT Grocery Data.xlsx"


class DatasetValidationError(Exception):
    """Raised when the dataset file is missing, unreadable, or fails schema validation."""


def load_grocery_data(source: Path | str | BinaryIO | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the BlinkIT Grocery Excel dataset and validate its schema.

    Args:
        source: Optional path or binary file-like object (e.g., Streamlit UploadedFile).
            Defaults to the project's relative `data/BlinkIT Grocery Data.xlsx`.

    Returns:
        Tuple of (raw DataFrame, metadata dictionary).

    Raises:
        DatasetValidationError: If the file cannot be read or is missing required columns.
    """
    if source is None:
        target: Path | BinaryIO = DEFAULT_DATA_PATH
        source_name = DEFAULT_DATA_PATH.name
        if not DEFAULT_DATA_PATH.exists():
            raise DatasetValidationError(
                f"Dataset file not found at '{DEFAULT_DATA_PATH}'. "
                "Please place 'BlinkIT Grocery Data.xlsx' inside the 'data/' folder or upload it in the sidebar."
            )
    elif isinstance(source, (str, Path)):
        target = Path(source)
        source_name = target.name
        if not target.exists():
            raise DatasetValidationError(f"Dataset file not found at '{target}'.")
    else:
        target = source
        source_name = getattr(source, "name", "Uploaded Excel File")

    try:
        if hasattr(target, "seek"):
            target.seek(0)
        wb = openpyxl.load_workbook(target, read_only=True, data_only=True)
        sheet_names = wb.sheetnames
        wb.close()

        if hasattr(target, "seek"):
            target.seek(0)
        df = pd.read_excel(target, sheet_name=sheet_names[0], engine="openpyxl")
    except Exception as exc:
        raise DatasetValidationError(f"Failed to read Excel file '{source_name}': {exc}") from exc

    # Normalize column names from stray whitespace while checking schema
    df.columns = [str(col).strip() for col in df.columns]
    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise DatasetValidationError(
            f"Uploaded dataset is missing required columns: {', '.join(missing_cols)}"
        )

    if df.empty:
        raise DatasetValidationError("The loaded Excel sheet contains 0 records.")

    metadata: dict[str, Any] = {
        "source_name": source_name,
        "sheet_names": sheet_names,
        "active_sheet": sheet_names[0],
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "memory_mb": round(float(df.memory_usage(deep=True).sum()) / (1024 * 1024), 3),
    }
    return df, metadata

