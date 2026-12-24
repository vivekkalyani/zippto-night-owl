# AI Judgment & Responsible AI Usage

**Project:** Zippto Night Owl — Decision Intelligence Platform  
**Author:** Vivek Kalyani  
**Competition:** India AI Open 2026  
**Track:** Data Analyst

## 1. AI usage philosophy

Generative AI was used as a development and analytical assistant throughout this project. AI supported problem decomposition, code generation, debugging, statistical methodology, dashboard development and business communication.

AI-generated outputs were treated as proposals requiring verification rather than automatically accepted facts. Final analytical conclusions were based on executed queries, observed data and validation results.

## 2. Where AI contributed

| Project stage | AI contribution | Verification method |
|---|---|---|
| Problem understanding | Translated business requirements into analytical tasks | Compared against the competition brief |
| Data cleaning | Suggested duplicate detection, timestamp normalisation and refund reconciliation | Raw-data profiling, duplicate audits and reconciliation checks |
| Data engineering | Assisted with DuckDB schema and analytical views | Row counts, relationship checks and cost reconciliation |
| Unit economics | Assisted with financial formulas and SQL queries | Verified against the supplied cost configuration |
| Experiment analysis | Suggested statistical tests, confidence intervals and bootstrap methods | Executed customer-level analysis using SciPy and Statsmodels |
| Forecasting | Suggested candidate models and chronological validation | Compared models through expanding-window backtesting |
| Dashboard | Generated Streamlit and Plotly implementation | Executed locally and compared visible KPIs against SQL results |
| Business communication | Assisted with executive recommendations | Cross-checked recommendations against validated analytical findings |

## 3. Actual AI mistakes and corrections

### Case 1 — Incorrect city correction count

During the data quality investigation, AI initially reported that 104,259 raw city values required standardisation.

The actual data profiling and city mapping audit established that 102,359 values required correction.

**Correction:** The verified count replaced the AI-generated figure in the analytical documentation.

**Lesson:** Numerical claims must be calculated from source data rather than accepted from conversational AI output.

### Case 2 — Incorrect dashboard KPI expectation

AI initially provided an expected overall contribution margin per order of ₹77.12.

The dashboard displayed ₹77.13. Reconciliation against the validated contribution margin and delivered order count confirmed that ₹77.13 was correct.

**Correction:** The expected KPI was updated to match the calculated result.

**Lesson:** Financial metrics should be calculated from unrounded underlying values, with rounding applied only for presentation.

### Case 3 — Forecasting implementation warning

AI-generated forecasting code attempted to round an entire DataFrame containing datetime columns. Pandas produced a warning because numeric rounding does not apply to datetime columns.

**Correction:** Rounding was restricted to numeric columns. The forecasting script was executed again, producing identical analytical results without the warning.

**GitHub evidence:** Commit `67f2e54`.

**Lesson:** Successful execution alone does not guarantee clean or maintainable code. Runtime warnings must also be investigated.

### Case 4 — DuckDB resource handling

The initial warehouse implementation encountered a resource-handling error when registering data after an unfinished query result.

**Correction:** Query results were fully consumed before subsequent database operations. The warehouse was rebuilt and validated successfully.

**Lesson:** AI-generated database code requires execution testing and careful resource management.

## 4. Analytical validation controls

| Validation | Verified result |
|---|---:|
| Raw order rows | 340,249 |
| Duplicate rows removed | 3,702 |
| Test orders removed after deduplication | 900 |
| Delivered orders retained | 316,981 |
| Refund records reconciled | 10,005 |
| Unmatched refunds | 0 |
| Post-launch delivered orders | 173,726 |
| Post-launch night orders | 29,343 |
| Assigned experiment customers | 42,000 |
| Store-night ledger records | 896 |
| Total night-store operating costs | ₹20,60,800 |

Additional controls included foreign-key validation, timestamp reconciliation, statistical balance checks, multiple-testing correction, chronological forecasting validation and dashboard KPI reconciliation.

## 5. Statistical and business judgment

AI-assisted analysis was interpreted with the following safeguards:

- Statistical significance was distinguished from commercial value.
- All assigned experiment customers were included, including customers with zero orders.
- Non-significant results were not interpreted as proof of no effect.
- Shared fixed-cost allocations were distinguished from incremental variable contribution.
- Repeat purchasing was not treated as proof of durable customer habits.
- Forecast validation performance was not presented as guaranteed future accuracy.
- Forecast uncertainty bands were explicitly identified as illustrative.
- Recommendations were based on profitability, customer behaviour and operational evidence together.

## 6. Human accountability

I used AI extensively as a development assistant. I executed the analytical pipeline locally, inspected outputs, investigated errors, validated results and maintained GitHub version history.

The final responsibility for understanding the methodology, interpreting results and presenting recommendations remains with me.

**Conclusion:** AI accelerated development, while source-data verification, statistical reasoning and execution-based validation established the reliability of the analytical findings.