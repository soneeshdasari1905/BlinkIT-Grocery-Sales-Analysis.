"""Export utilities for CSV, analytical summaries, and PDF executive reports."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any

import pandas as pd
from fpdf import FPDF, XPos, YPos

from modules.analysis import compute_kpis, groupby_sales_summary, outlet_performance_summary
from modules.visualizations import build_seaborn_statistical_figure, figure_to_png_bytes


def _pdf_safe_text(text: str) -> str:
    """Sanitize text for standard Latin-1 PDF fonts."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2192": "->",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def build_analytical_summary_markdown(
    df: pd.DataFrame,
    quality_report: dict[str, Any],
    insights: dict[str, Any],
) -> str:
    """Create a downloadable Markdown summary of current KPIs, quality audit, and insights."""
    kpis = compute_kpis(df)
    cat_df = groupby_sales_summary(df, "Item Type").head(5)
    outlet_df = outlet_performance_summary(df).head(5)

    lines = [
        "# BlinkIT Grocery Sales Analysis - Executive Summary",
        "**Prepared for:** Sapphire IQ  ",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"**Active Records:** {kpis['total_records']:,} | **Unique Products:** {kpis['unique_products']:,} | **Outlets:** {kpis['total_outlets']:,}",
        "",
        "## 1. Key Performance Indicators",
        f"- **Total Sales:** ${kpis['total_sales']:,.2f}",
        f"- **Average Sales per Record:** ${kpis['avg_sales']:,.2f}",
        f"- **Median Sales:** ${kpis['median_sales']:,.2f}",
        f"- **Average Customer Rating:** {kpis['avg_rating']:.2f} / 5.00",
        "",
        "## 2. Data Quality Audit (Full Dataset)",
        f"- **Original Shape:** {quality_report['before_shape'][0]:,} rows x {quality_report['before_shape'][1]} cols",
        f"- **Missing Values Resolved:** {quality_report['imputation_breakdown']['total_missing']:,} Item Weight nulls imputed",
        f"- **Exact Duplicate Rows:** {quality_report['before_duplicates']}",
        f"- **Zero Visibility Records Flagged:** {quality_report['before_zero_visibility']:,}",
        "",
        "## 3. Top 5 Product Categories",
    ]
    for _, row in cat_df.iterrows():
        lines.append(
            f"- **{row['Item Type']}**: ${row['Total Sales']:,.2f} ({row['Sales Share %']:.2f}% share, avg ${row['Average Sales']:,.2f})"
        )

    lines.append("")
    lines.append("## 4. Top 5 Performing Outlets")
    for _, row in outlet_df.iterrows():
        lines.append(
            f"- **{row['Outlet Identifier']}** ({row['Outlet Type']}, {row['Location Type']}): "
            f"${row['Total Sales']:,.2f} ({row['Sales Share %']:.2f}% share)"
        )

    lines.append("")
    lines.append("## 5. Key Findings")
    for item in insights.get("key_findings", []):
        lines.append(f"- **{item['title']}**: {item['detail']}")

    lines.append("")
    lines.append("## 6. Strategic Recommendations")
    for rec in insights.get("recommendations", []):
        lines.append(f"- **{rec['title']}**: {rec['detail']}")

    return "\n".join(lines)


def build_pdf_report(
    df: pd.DataFrame,
    quality_report: dict[str, Any],
    insights: dict[str, Any],
) -> bytes:
    """Generate a multi-section executive PDF report using FPDF2 and Seaborn charts."""
    kpis = compute_kpis(df)
    cat_df = groupby_sales_summary(df, "Item Type").head(8)
    outlet_df = outlet_performance_summary(df).head(5)

    pdf = FPDF()
    pdf.set_margins(12, 12, 12)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header bar
    pdf.set_fill_color(10, 25, 47)
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(12, 7)
    pdf.cell(
        pdf.epw,
        8,
        _pdf_safe_text("Sapphire IQ | BlinkIT Grocery Sales Analysis Report"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_xy(12, 16)
    pdf.cell(
        pdf.epw,
        6,
        _pdf_safe_text(
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} | Active Selection: {kpis['total_records']:,} records"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.ln(10)
    pdf.set_text_color(10, 25, 47)

    # KPI Summary Section
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(pdf.epw, 8, "1. Executive KPI Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 41, 59)
    kpi_lines = [
        f"Total Sales: ${kpis['total_sales']:,.2f}   |   Average Sales: ${kpis['avg_sales']:,.2f}   |   Median Sales: ${kpis['median_sales']:,.2f}",
        f"Unique Products: {kpis['unique_products']:,}   |   Active Outlets: {kpis['total_outlets']:,}   |   Average Rating: {kpis['avg_rating']:.2f} / 5.00",
    ]
    for line in kpi_lines:
        pdf.cell(pdf.epw, 6, _pdf_safe_text(line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(3)
    # Data Quality Summary
    pdf.set_text_color(10, 25, 47)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(pdf.epw, 8, "2. Data Quality & Cleaning Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(30, 41, 59)
    imp = quality_report["imputation_breakdown"]
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.epw,
        5.5,
        _pdf_safe_text(
            f"Dataset verified at {quality_report['before_shape'][0]:,} rows x {quality_report['before_shape'][1]} columns "
            f"with {quality_report['before_duplicates']} duplicate rows. Standardized Item Fat Content into 2 canonical labels "
            f"(Low Fat, Regular) and imputed all {imp['total_missing']:,} missing Item Weight values "
            f"({imp['imputed_by_sku']:,} via SKU match, {imp['imputed_by_type']:,} via Item Type median). "
            f"Flagged {quality_report['before_zero_visibility']:,} zero-visibility records without automatic deletion."
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.ln(3)
    # Top Categories Table
    pdf.set_text_color(10, 25, 47)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(pdf.epw, 8, "3. Top Product Categories by Sales", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(241, 245, 249)
    pdf.cell(68, 7, "Item Type", border=1, fill=True)
    pdf.cell(35, 7, "Total Sales", border=1, fill=True, align="R")
    pdf.cell(30, 7, "Avg Sales", border=1, fill=True, align="R")
    pdf.cell(28, 7, "Share %", border=1, fill=True, align="R")
    pdf.cell(25, 7, "Rating", border=1, fill=True, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "", 9)
    for _, row in cat_df.iterrows():
        pdf.cell(68, 6.5, _pdf_safe_text(str(row["Item Type"])), border=1)
        pdf.cell(35, 6.5, f"${row['Total Sales']:,.2f}", border=1, align="R")
        pdf.cell(30, 6.5, f"${row['Average Sales']:,.2f}", border=1, align="R")
        pdf.cell(28, 6.5, f"{row['Sales Share %']:.2f}%", border=1, align="R")
        pdf.cell(25, 6.5, f"{row['Average Rating']:.2f}", border=1, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Top Outlets
    pdf.ln(4)
    pdf.set_text_color(10, 25, 47)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(pdf.epw, 8, "4. Top Performing Outlets", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(30, 41, 59)
    for _, row in outlet_df.iterrows():
        pdf.cell(
            pdf.epw,
            6,
            _pdf_safe_text(
                f"* {row['Outlet Identifier']} ({row['Outlet Type']}, {row['Location Type']}): "
                f"${row['Total Sales']:,.2f} ({row['Sales Share %']:.2f}% share, avg ${row['Average Sales']:,.2f})"
            ),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

    # Embed Seaborn Statistical Visual
    if len(df) >= 5:
        fig = build_seaborn_statistical_figure(df)
        img_bytes = figure_to_png_bytes(fig)
        pdf.add_page()
        pdf.set_text_color(10, 25, 47)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(pdf.epw, 8, "5. Statistical Diagnostics (Correlation & Sales Distribution)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.image(BytesIO(img_bytes), x=12, y=22, w=pdf.epw)
        pdf.set_y(102)
    else:
        pdf.ln(4)

    # Key Findings & Recommendations
    pdf.set_text_color(10, 25, 47)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(pdf.epw, 8, "6. Key Findings & Actionable Recommendations", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(30, 41, 59)

    for finding in insights.get("key_findings", []):
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(pdf.epw, 5.5, _pdf_safe_text(f"* {finding['title']}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(pdf.epw, 5, _pdf_safe_text(f"  {finding['detail']}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(1)

    pdf.ln(2)
    for rec in insights.get("recommendations", []):
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(pdf.epw, 5.5, _pdf_safe_text(rec["title"]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(pdf.epw, 5, _pdf_safe_text(f"  {rec['detail']}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(1)

    output = pdf.output()
    return bytes(output) if isinstance(output, (bytes, bytearray)) else output.encode("latin-1")
