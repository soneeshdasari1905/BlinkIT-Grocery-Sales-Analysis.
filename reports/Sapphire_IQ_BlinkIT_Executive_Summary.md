# BlinkIT Grocery Sales Analysis - Executive Summary
**Prepared for:** Sapphire IQ  
**Generated:** 2026-12-06 13:04:11  
**Active Records:** 8,523 | **Unique Products:** 1,559 | **Outlets:** 10

## 1. Key Performance Indicators
- **Total Sales:** $1,201,681.49
- **Average Sales per Record:** $140.99
- **Median Sales:** $143.01
- **Average Customer Rating:** 3.97 / 5.00

## 2. Data Quality Audit (Full Dataset)
- **Original Shape:** 8,523 rows x 12 cols
- **Missing Values Resolved:** 1,463 Item Weight nulls imputed
- **Exact Duplicate Rows:** 0
- **Zero Visibility Records Flagged:** 526

## 3. Top 5 Product Categories
- **Fruits and Vegetables**: $178,124.08 (14.82% share, avg $144.58)
- **Snack Foods**: $175,433.92 (14.60% share, avg $146.19)
- **Household**: $135,976.53 (11.32% share, avg $149.42)
- **Frozen Foods**: $118,558.88 (9.87% share, avg $138.50)
- **Dairy**: $101,276.46 (8.43% share, avg $148.50)

## 4. Top 5 Performing Outlets
- **OUT035** (Supermarket Type1, Tier 2): $133,103.91 (11.08% share)
- **OUT046** (Supermarket Type1, Tier 1): $132,113.37 (10.99% share)
- **OUT013** (Supermarket Type1, Tier 3): $131,809.02 (10.97% share)
- **OUT018** (Supermarket Type2, Tier 3): $131,477.78 (10.94% share)
- **OUT045** (Supermarket Type1, Tier 2): $130,942.78 (10.90% share)

## 5. Key Findings
- **Revenue Concentration in Core Categories**: Fruits and Vegetables ($178,124.08, 14.8% share) and Snack Foods ($175,433.92, 14.6% share) are the top revenue generators, together contributing 29.4% of total sales.
- **Dominant Outlet Format & Location Tier**: Supermarket Type1 drives 65.5% of revenue ($787,549.89), while Tier 3 locations lead geographic sales at $472,133.03 (39.3%). Medium-sized outlets lead by size at $507,895.74.
- **Top vs. Lagging Individual Outlets**: OUT035 (Supermarket Type1, Tier 2) achieved the highest total sales ($133,103.91, avg $143.12), whereas OUT019 (Grocery Store) generated the lowest ($73,807.58).
- **Consumer Preference & Fat Content Mix**: Low Fat items account for 64.6% of total sales across 8,523 records, with an overall customer rating of 3.97 / 5.00.
- **Weak Linear Correlation Between Continuous Attributes and Item Sales**: Pearson correlations with Sales are near zero — Item Visibility (r = -0.0013), Item Weight (r = 0.0260), and Rating (r = 0.0113). Note: correlation reflects linear association only and does not imply causation; sales performance appears driven more by assortment breadth and outlet footprint than unit weight or rating.

## 6. Strategic Recommendations
- **1. Prioritize Inventory Allocation for High-Velocity & High-Ticket Categories**: Maintain safety stock and rapid replenishment for Fruits and Vegetables and Snack Foods (highest volume) alongside Household (highest average ticket at $149.42 per record) to maximize capital turnover.
- **2. Replicate Top-Performing Outlet Playbooks Across Lagging Locations**: Benchmark assortment depth and fulfillment workflows from OUT035 and Supermarket Type1 stores in Tier 3 markets to uplift lower-volume outlets like OUT019.
- **3. Audit & Fix Zero-Visibility SKUs**: Investigate the 526 records with zero recorded visibility to verify shelf/app placement logging and test targeted promotional placement for high-margin SKUs.
- **4. Expand Low-Fat Assortment & Cross-Merchandising**: With Low Fat products capturing 64.6% of revenue, prioritize Low Fat SKU variants within Snack Foods, Dairy, and Beverages while bundling slower-moving categories like Seafood with top-selling staples.
- **5. Enforce Master SKU Weight & Data Governance at Onboarding**: Standardize fat-content taxonomy at data entry and enforce mandatory Item Weight lookup by SKU (eliminating the 1,463 historical weight gaps observed in OUT027 and OUT019).