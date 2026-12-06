<img width="1911" height="946" alt="Screenshot 2026-12-06 132501" src="https://github.com/user-attachments/assets/ebe9c078-cf92-4b93-bbdb-2ba3c1d95344" />
<img width="1911" height="927" alt="Screenshot 2026-12-06 132445" src="https://github.com/user-attachments/assets/ac9ee25e-ae6e-4f4b-bbd4-b68b3676f0f5" />
<img width="1911" height="947" alt="Screenshot 2026-12-06 132423" src="https://github.com/user-attachments/assets/222d1b5b-50c0-4d40-8e71-b0dfb6e4c44f" />
# BlinkIT Grocery Sales Analysis — Sapphire IQ

An end-to-end, interactive **Retail & Grocery Sales Analytics Dashboard** built with Python, Pandas, NumPy, Matplotlib, Seaborn, Plotly, OpenPyXL, FPDF2, and Streamlit using the real `BlinkIT Grocery Data.xlsx` dataset (8,523 records, 12 columns).

---

## Project Objectives (Sapphire IQ)

1. **Understand Business & Sales Performance**: Analyze product categories, outlet formats, location tiers, overall revenue, and customer ratings.
2. **Data Quality & Cleaning**: Audit missing values, duplicate rows, data types, fat-content label inconsistencies (`LF`, `low fat`, `Low Fat`, `reg`, `Regular`), missing `Item Weight` values (hierarchical SKU + Item Type imputation), and statistical IQR outliers without automatic deletion.
3. **Identify Sales Performance Drivers**: Quantify relationships between `Sales` and product/outlet dimensions via GroupBy aggregations, Pearson & Spearman correlations (explicitly distinguishing correlation from causation), and high- vs. low-performer quartile analysis.
4. **Business Decision Support**: Generate dynamic, data-driven findings and actionable recommendations for inventory planning, assortment mix, merchandising visibility, and outlet optimization.

---

## Project Structure

```text
BlinkIT_Grocery_Sales_Analysis/
│
├── app.py                          # Main Streamlit multi-page dashboard
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation & setup guide
│
├── .streamlit/
│   └── config.toml                 # Sapphire IQ / BlinkIT theme configuration
│
├── data/
│   └── BlinkIT Grocery Data.xlsx   # Original Excel dataset (preserved)
│
├── modules/
│   ├── __init__.py
│   ├── data_loader.py              # OpenPyXL loader & schema validation
│   ├── data_cleaning.py            # Cleaning pipeline, imputation, IQR audit
│   ├── analysis.py                 # KPIs, GroupBy, correlations, insights
│   ├── visualizations.py           # Plotly interactive charts & Seaborn plots
│   └── reporting.py                # CSV, Markdown, and PDF report exports
│
├── reports/                        # Generated executive reports
├── assets/
│   └── style.css                   # Custom Navy & BlinkIT-Green dashboard UI
│
└── tests/
    └── test_pipeline.py            # Automated tests for modules & all 6 pages
```

---

## Dashboard Pages

1. **Executive Overview**: 5 live KPI cards, Sales by Item Type, Outlet Type, Outlet Location, Fat Content donut chart, and filtered dataset preview + CSV export.
2. **Product Analytics**: Top 10 categories, Sales distribution histogram + box plot, Fat Content breakdown by category, Item Visibility and Item Weight distributions, and full category metrics table.
3. **Outlet Analytics**: Outlet ranking, Outlet Type comparison, Outlet Size & Location Tier comparisons, Outlet Establishment Year dual-axis trend, and outlet-level metrics table.
4. **Data Quality**: Original dataset metadata, Before- vs. After-cleaning summary table, Missing Value audit, Fat Content standardization breakdown, 1.5 x IQR outlier table (with retention rationale), numeric stats comparison, and cleaned CSV download.
5. **Advanced Analytics**: Interactive Plotly correlation matrix, Pearson & Spearman driver table, Seaborn/Matplotlib statistical diagnostics, Rating band analysis, Visibility vs. Sales and Weight vs. Sales scatter plots with linear trendlines, and High- vs. Low-performer comparisons.
6. **Business Insights**: Dynamically computed key findings, top-performing categories, best outlets, areas needing improvement, strategic recommendations, plus downloadable Markdown summary, Category CSV, and Executive PDF report.

---

## Running Locally

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the Dashboard
```bash
streamlit run app.py
```
Then open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.

### 3. Run Automated Tests
```bash
pytest -v
```
final link 
https://blinkit-grocery-sales-analysis-hpjmtzgit78kexy5cdixwh.streamlit.app/
