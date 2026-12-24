
<div align="center">

# ZIPPTO | Night Owl Intelligence

### Profitability, Growth & Strategic Decision Intelligence

An end-to-end analytics platform evaluating the financial sustainability,
customer behaviour and promotional effectiveness of midnight grocery delivery.

[![Live Dashboard](https://img.shields.io/badge/Live-Dashboard-6366F1?style=for-the-badge&logo=streamlit)](https://zippto-night-owl-vivek.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Deployed-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://zippto-night-owl-vivek.streamlit.app)

**India AI Open 2026 | Data Analyst Track**

Developed by **Vivek Kalyani**

</div>

---

## Executive Summary

Zippto introduced midnight-to-4 AM grocery delivery across four cities,
supported by a randomized free-delivery promotion.

While the Growth team believed the initiative could establish long-term
customer habits, the CFO questioned its financial sustainability.

This project combines data engineering, SQL analytics, financial modelling,
statistical experimentation, machine learning and interactive business
intelligence to evaluate that decision.

### Key Business Findings

| Business Metric | Result |
|---|---:|
| Raw transaction records | 340,249 |
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Post-launch net GMV | INR 9.51 crore |
| Night contribution margin | -INR 6.32 lakh |
| Day contribution margin per order | INR 97.17 |
| Night contribution margin per order | -INR 21.52 |
| Night customer repeat rate | 85.72% |
| Randomized experiment population | 42,000 |
| Free-delivery frequency lift | 14.85% |
| Forecast model backtesting WAPE | 3.07% |

### Strategic Recommendation

**Optimize before scaling.**

- Pause expansion of the existing night-delivery operating model.
- Replace blanket free delivery with controlled pricing experiments.
- Prioritize Bengaluru and Mumbai for profitability pilots.
- Evaluate operating coverage in Hyderabad and Gurugram.
- Require sustained positive contribution margin before expansion.

---

## Project Deliverables

| Deliverable | Access |
|---|---|
| Live Intelligence Dashboard | [Launch Application](https://zippto-night-owl-vivek.streamlit.app) |
| Corporate Analytics Report | [Read PDF](reports/Zippto_Night_Owl_Analytics_Report.pdf) |
| Executive CFO Decision Memo | [Read Memo](reports/CFO_Decision_Memo.pdf) |
| Business Questions and Answers | [View Analysis](reports/business_answers.md) |
| Executable SQL Queries | [View SQL](sql/02_business_questions.sql) |
| Data Quality Audit | [View Audit](reports/data_quality_audit.csv) |
| AI Judgment Documentation | [View Documentation](reports/ai_judgment.md) |

---

## System Architecture

```mermaid
flowchart TD
    A[Official Competition Dataset] --> B[Data Profiling]
    B --> C[Data Cleaning and Validation]
    C --> D[Processed Parquet Datasets]
    D --> E[DuckDB Analytical Warehouse]

    E --> F[SQL Business Analytics]
    E --> G[Statistical Experiment Analysis]
    E --> H[Machine Learning Forecasting]
    E --> I[Dashboard Data Preparation]

    F --> J[Validated Analytical Reports]
    G --> J
    H --> J

    I --> K[Streamlit Intelligence Platform]
    J --> K
    J --> L[Ask Zippto NLP Copilot]
    J --> M[Corporate PDF Reports]

    L --> K
    K --> N[Streamlit Community Cloud]
```

The architecture separates data preparation, analytical processing,
business logic and presentation to support reproducibility and
maintainability.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python 3.13 |
| Data Engineering | Pandas, NumPy, PyArrow |
| Analytical Warehouse | DuckDB |
| Business Analytics | SQL |
| Statistical Analysis | SciPy, Statsmodels |
| Machine Learning | Scikit-learn |
| Natural Language Processing | TF-IDF, Cosine Similarity |
| Data Visualization | Plotly, Matplotlib |
| Application Framework | Streamlit |
| Reporting | ReportLab |
| Version Control | Git, GitHub |
| Deployment | Streamlit Community Cloud |

---

## Data Engineering & Quality

The raw dataset contains transaction records, customer information,
store and rider dimensions, experiment assignments and operating costs.

The cleaning pipeline addresses:

- Exact duplicate transactions.
- Logical duplicate order identifiers.
- Inconsistent city naming conventions.
- Mixed UTC and IST timestamps.
- Test transactions.
- Cancelled orders.
- Standalone negative refund transactions.
- Dimension-key integrity.
- Missing delivery durations and optional promotional fields.

### Data Quality Results

| Validation | Result |
|---|---:|
| Exact duplicates removed | 1,133 |
| Logical duplicates removed | 2,569 |
| Total duplicates removed | 3,702 |
| Nonstandard city values identified | 102,359 |
| Raw UTC timestamps normalized | 102,224 |
| Deduplicated test orders excluded | 900 |
| Cancelled orders excluded | 8,661 |
| Refund records reconciled | 10,005 |
| Unmatched refunds | 0 |
| Final delivered orders | 316,981 |

![Transaction Reconciliation](reports/figures/01_data_cleaning.png)

All analytical features are derived after timestamp normalization
and transaction reconciliation.

---

## Financial & Unit Economics Analysis

The financial model follows the supplied competition cost sheet.

```text
Net GMV = Gross GMV - Refunds

Net Revenue = 0.22 × (GMV - Discount) + Delivery Fee

Variable Contribution Margin =
    Net Revenue - Rider Cost - Packaging Cost

Contribution Margin =
    Variable Contribution Margin - Applicable Store-Night Costs
```

Refunds reduce net GMV. Net revenue retains the definition provided
in the original competition cost sheet.

### Day vs Night Performance

| Metric | Day | Night |
|---|---:|---:|
| Orders | 144,383 | 29,343 |
| Average order value | INR 575.30 | INR 475.08 |
| Contribution margin/order | INR 97.17 | -INR 21.52 |
| On-time delivery | 66.58% | 80.31% |
| Refunded GMV rate | 1.81% | 2.72% |

![Day Night Profitability](reports/figures/02_day_night_profitability.png)

### City-Level Profitability

| City | Night Margin per Order |
|---|---:|
| Bengaluru | -INR 1.77 |
| Mumbai | -INR 9.41 |
| Gurugram | -INR 50.65 |
| Hyderabad | -INR 52.14 |

![City Profitability](reports/figures/03_city_profitability.png)

Bengaluru is closest to break-even, while Hyderabad has the weakest
per-order economics. Gurugram has the largest absolute night loss.

### Cost Decomposition

The model accounts for 896 store-night operating records and
INR 20.61 lakh in fixed night-store costs.

![Revenue to Margin](reports/figures/04_night_margin_waterfall.png)

At unchanged variable margin and fixed costs, approximately
42,308 night orders are required to break even, representing
44.18% additional demand over the observed period.

---

## Randomized Experiment Analysis

The free-delivery experiment was evaluated using an
intention-to-treat approach across all assigned users,
including users who placed no orders.

### Experiment Population

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night buyers | 4,426 | 4,542 |
| Night conversion | 21.18% | 21.53% |
| Night orders | 13,589 | 15,754 |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Night AOV | INR 474.54 | INR 475.54 |
| Night variable margin/order | INR 61.99 | INR 37.26 |

### Statistical Methodology

- Sample ratio mismatch checks.
- City-level assignment balance.
- Pre-launch customer behaviour balance.
- Customer-level Welch hypothesis tests.
- 95% confidence intervals.
- Holm multiple-testing correction.
- Customer-level bootstrap with 2,000 iterations.

### Key Experiment Findings

| Outcome | Treatment Effect | Interpretation |
|---|---:|---|
| Night orders per assigned user | +14.85% relative | Significant |
| Night conversion | +0.35 percentage points | Not significant |
| Night AOV | +INR 0.99 | Not significant |
| Night variable margin per user | -INR 12.48 | Significant |
| Total allocated margin per user | -INR 14.16 | Significant |

![Financial Confidence Intervals](reports/figures/06_financial_confidence_intervals.png)

Free delivery increases order frequency but reduces incremental
night variable contribution margin.

Allocated fixed-cost margins are descriptive and should not
be interpreted as causal incremental operating costs.

### Novelty Effect

![Novelty Effect](reports/figures/05_experiment_novelty.png)

The promotional frequency lift declined from approximately
36.57% in week one to nearly zero in week eight.

The late-versus-early treatment effect was statistically negative,
indicating that the initial promotional response weakened over time.

### Daytime Spillover

No statistically significant daytime order or contribution-margin
spillover was detected.

This does not establish that spillover is absent.

---

## Machine Learning Demand Forecasting

Three forecasting approaches were evaluated using expanding-window
time-series validation.

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Random Forest | 15.67 | 20.59 | 3.07% |
| Ridge Regression | 17.82 | 21.67 | 3.48% |
| Seasonal Naive | 20.10 | 25.44 | 3.92% |

**Selected Model: Random Forest**

### Feature Engineering

- Calendar and trend features.
- Cyclical weekday representations.
- Weekend indicators.
- Lagged demand features.
- Rolling historical demand averages.

Recursive forecasting prevents future actual observations from
entering forecast features.

### Forecast Results

| Metric | Result |
|---|---:|
| Historical observations | 56 nights |
| Forecast horizon | 28 days |
| Forecast night orders | 14,318 |
| Average forecast daily orders | 511 |
| Daily break-even orders | 756 |
| Forecast contribution margin | -INR 3.33 lakh |

![Demand Forecast](reports/figures/07_demand_forecast.png)

The forecast covers 23 November to 20 December 2026,
generated from the dataset cutoff of 22 November 2026.

It is not a live forecast from the current date.

The displayed uncertainty bands are illustrative empirical
error bands rather than calibrated prediction intervals.

### Financial Scenario Analysis

![Break Even Sensitivity](reports/figures/08_break_even_sensitivity.png)

The interactive scenario simulator evaluates alternative
demand growth, fixed-cost reduction and variable-margin assumptions.

---

## Interactive Intelligence Platform

The Streamlit application contains six analytical workspaces.

| Workspace | Functionality |
|---|---|
| Executive Overview | Business KPIs and portfolio performance |
| Profitability Intelligence | Revenue, cost and city/store profitability |
| Experiment Lab | A/B testing and statistical evidence |
| Customer Insights | Repeat purchasing, refunds and delivery performance |
| Demand Forecast | Forecast results and financial simulation |
| Ask Zippto | Natural-language analytical insight retrieval |

Interactive features include:

- City filters.
- Launch-week filters.
- Day/night segmentation.
- Experiment-group filters.
- Store-level drill-down.
- Analytical CSV downloads.
- Financial scenario simulation.

Experiment and forecast workspaces retain their documented
full-population analytical scope.

[Launch the Intelligence Platform](https://zippto-night-owl-vivek.streamlit.app)

---

## Dashboard Gallery

### Executive Overview

![Executive Overview](assets/screenshots/01_executive_overview.png)

### Profitability Intelligence

![Profitability Intelligence](assets/screenshots/02_profitability.png)

### Experiment Lab

![Experiment Lab](assets/screenshots/03_experiment_lab.png)

### Customer Insights

![Customer Insights](assets/screenshots/04_customer_insights.png)

### Demand Forecast

![Demand Forecast](assets/screenshots/05_demand_forecast.png)

### Ask Zippto

![Ask Zippto](assets/screenshots/06_ask_zippto.png)

---

## Ask Zippto — Analytics Copilot

Ask Zippto is a lightweight retrieval-based NLP assistant
that connects natural-language questions to validated analytical reports.

### Architecture

```mermaid
flowchart LR
    A[User Question] --> B[TF-IDF Vectorization]
    B --> C[Cosine Similarity]
    C --> D{Supported Intent?}
    D -->|Yes| E[Validated Analytical Result]
    D -->|No| F[Unsupported Question Response]
    E --> G[Answer and Source]
```

### Example Questions

- Is night delivery profitable?
- Which city is closest to break-even?
- Did free delivery increase order frequency?
- Is the promotional effect sustainable?
- How many orders are required to break even?
- What does the demand forecast indicate?

The assistant does not require an external LLM API.

It supports predefined analytical intents, provides source
references and rejects unsupported questions rather than
inventing results.

It is not an unrestricted text-to-SQL system.

---

## Repository Structure

```text
zippto-night-owl/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   └── screenshots/
│
├── data/                       # Generated locally
│   ├── raw/
│   ├── processed/
│   └── warehouse/
│
├── dashboard/
│   └── data/                   # Generated at runtime
│
├── reports/
│   ├── figures/
│   ├── CFO_Decision_Memo.pdf
│   ├── Zippto_Night_Owl_Analytics_Report.pdf
│   ├── ai_judgment.md
│   ├── business_answers.md
│   └── analytical reports
│
├── sql/
│   ├── 01_unit_economics.sql
│   └── 02_business_questions.sql
│
├── src/
│   ├── analytics_assistant.py
│   ├── bootstrap.py
│   ├── build_warehouse.py
│   ├── business_questions.py
│   ├── data_cleaning.py
│   ├── data_profiling.py
│   ├── data_quality_investigation.py
│   ├── demand_forecasting.py
│   ├── duplicate_refund_audit.py
│   ├── experiment_analysis.py
│   ├── generate_report.py
│   ├── generate_report_figures.py
│   ├── prepare_dashboard_data.py
│   └── unit_economics.py
│
├── app.py
├── requirements.txt
├── requirements-dev.txt
├── requirements-report.txt
└── README.md
```

---

## Installation & Reproducibility

### 1. Clone the Repository

```bash
git clone https://github.com/vivekkalyani/zippto-night-owl.git
cd zippto-night-owl
```

### 2. Create a Virtual Environment

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 3. Install Application Dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize the Data Pipeline

```bash
python src/bootstrap.py
```

The bootstrap pipeline downloads the official competition archive,
validates its structure, cleans the transactions, builds the
DuckDB warehouse and generates dashboard-ready Parquet files.

Dataset access and processing remain subject to the competition's
data-use terms.

### 5. Launch the Application

```bash
streamlit run app.py
```

### 6. Reproduce Analytical Reports

```bash
python src/data_profiling.py
python src/data_quality_investigation.py
python src/duplicate_refund_audit.py
python src/data_cleaning.py
python src/build_warehouse.py
python src/unit_economics.py
python src/business_questions.py
python src/experiment_analysis.py
python src/demand_forecasting.py
python src/prepare_dashboard_data.py
```

### 7. Generate PDF Reports

```bash
pip install -r requirements-report.txt

python src/generate_report_figures.py
python src/generate_report.py
```

---

## Validation & Data Governance

The project incorporates validation controls for:

- Transaction reconciliation.
- Duplicate order removal.
- Timestamp normalization.
- Dimension-key integrity.
- Refund matching.
- Store-night cost allocation.
- Financial reconciliation.
- SQL answer consistency.
- Experiment population coverage.
- Dashboard analytical totals.
- Forecasting output generation.

Raw transaction files, processed datasets, warehouse databases
and customer-level dashboard data are excluded from version control.

Customer-frequency records are pseudonymized and generated
at runtime to support repeat-rate calculations.

---

## AI Judgment

AI tools assisted with planning, code drafting, debugging,
analytical methodology and presentation.

All reported findings were checked against executed analytical
outputs and source definitions.

An initial AI-generated estimate of 104,259 nonstandard city
values was corrected to 102,359 after reviewing the actual
data audit.

This illustrates the importance of verifying AI-generated
claims against reproducible evidence.

[Read the complete AI judgment documentation](reports/ai_judgment.md)

---

## Limitations

- Analysis covers four cities and a limited observation period.
- Repeat purchasing does not establish durable habit formation.
- Statistical non-significance does not establish absence of an effect.
- Fixed-cost allocations are not causal incremental cost estimates.
- Forecasting uses only 56 historical nights.
- Forecast validation uses shorter horizons than the final forecast.
- Financial scenarios depend on their stated operating assumptions.
- The NLP assistant supports predefined analytical topics.
- Cloud availability depends on the hosting service and dataset access.

---

## Competition Coverage

| Requirement | Implementation |
|---|---|
| M1 - Data Quality | Data cleaning and validation pipeline |
| M2 - Unit Economics | Financial and city profitability analysis |
| M3 - Business Questions | Twelve SQL-based answers |
| M4 - Experiment Analysis | Statistical A/B testing |
| M5 - Dashboard | Interactive Streamlit application |
| M6 - CFO Memo | Standalone executive PDF |
| M7 - AI Judgment | Documented AI usage and verification |
| Bonus - Spillover | Daytime treatment-effect analysis |
| Bonus - Forecasting | Four-week demand forecasting |
| Bonus - Ask Data | Retrieval-based NLP copilot |

---

## Author

**Vivek Kalyani**

B.Tech Information Technology | Microsoft PL-300 Certified

Data Analytics · Business Intelligence · SQL · Python · Machine Learning

[GitHub Profile](https://github.com/vivekkalyani)

---

## Acknowledgement

This project was developed for the India AI Open 2026
Data Analyst Track using the supplied Zippto Night Owl
competition dataset.

The project is an analytical case study and is not an
official commercial Zippto application.

<div align="center">

**Transforming Data into Business Decisions**

</div>
