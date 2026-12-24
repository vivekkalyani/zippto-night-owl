
"""
Zippto Night Owl
Corporate Analytics Report and CFO Decision Memo
"""

from pathlib import Path
from xml.sax.saxutils import escape
import json

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak
)


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

NAVY = colors.HexColor("#0B1220")
INDIGO = colors.HexColor("#4F46E5")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#E2E8F0")
RED = colors.HexColor("#B91C1C")

AUTHOR = "Vivek Kalyani"

GITHUB = (
    "https://github.com/vivekkalyani/"
    "zippto-night-owl"
)

DASHBOARD = (
    "https://zippto-night-owl-vivek.streamlit.app"
)

PAGE_WIDTH, PAGE_HEIGHT = A4
CONTENT_WIDTH = PAGE_WIDTH - 96

styles = getSampleStyleSheet()

styles.add(ParagraphStyle(
    name="ReportTitle",
    fontName="Helvetica-Bold",
    fontSize=30,
    leading=35,
    textColor=NAVY,
    spaceAfter=16
))

styles.add(ParagraphStyle(
    name="SectionTitle",
    fontName="Helvetica-Bold",
    fontSize=22,
    leading=26,
    textColor=NAVY,
    spaceAfter=14
))

styles.add(ParagraphStyle(
    name="Subheading",
    fontName="Helvetica-Bold",
    fontSize=12,
    leading=16,
    textColor=INDIGO,
    spaceBefore=10,
    spaceAfter=6
))

styles.add(ParagraphStyle(
    name="ReportBody",
    fontName="Helvetica",
    fontSize=10,
    leading=14,
    textColor=NAVY,
    spaceAfter=8
))

styles.add(ParagraphStyle(
    name="SmallText",
    fontName="Helvetica",
    fontSize=8,
    leading=11,
    textColor=SLATE,
    spaceAfter=5
))

styles.add(ParagraphStyle(
    name="TableText",
    fontName="Helvetica",
    fontSize=8,
    leading=10,
    textColor=NAVY
))

styles.add(ParagraphStyle(
    name="TableHeader",
    fontName="Helvetica-Bold",
    fontSize=8,
    leading=10,
    textColor=colors.white
))

styles.add(ParagraphStyle(
    name="Eyebrow",
    fontName="Helvetica-Bold",
    fontSize=10,
    leading=14,
    textColor=INDIGO,
    spaceAfter=12
))


def load(name):
    return pd.read_csv(REPORTS / name)


def p(text, style="ReportBody"):
    return Paragraph(str(text), styles[style])


def heading(text):
    return p(text, "SectionTitle")


def sub(text):
    return p(text, "Subheading")


def number(value):
    return f"{float(value):,.0f}"


def inr(value):
    return f"INR {float(value):,.2f}"


def lakh(value):
    return f"INR {float(value) / 100000:,.2f} lakh"


def crore(value):
    return f"INR {float(value) / 10000000:,.2f} crore"


def table(headers, rows, widths=None):

    data = [
        [
            p(escape(str(value)), "TableHeader")
            for value in headers
        ]
    ]

    for row in rows:

        data.append([
            p(escape(str(value)), "TableText")
            for value in row
        ])

    if widths is None:
        widths = [
            CONTENT_WIDTH / len(headers)
        ] * len(headers)

    result = Table(
        data,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT"
    )

    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, LIGHT]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDER)
    ]))

    return result


def figure(filename, max_height=220):

    path = FIGURES / filename

    width, height = ImageReader(
        str(path)
    ).getSize()

    scale = min(
        CONTENT_WIDTH / width,
        max_height / height
    )

    return Image(
        str(path),
        width=width * scale,
        height=height * scale
    )


def source(text):
    return p(
        "Source: " + escape(text),
        "SmallText"
    )


def footer(canvas, doc):

    canvas.saveState()

    canvas.setStrokeColor(BORDER)

    canvas.line(
        48, 43,
        PAGE_WIDTH - 48, 43
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)

    canvas.drawString(
        48, 29,
        "ZIPPTO | NIGHT OWL INTELLIGENCE"
    )

    canvas.drawRightString(
        PAGE_WIDTH - 48,
        29,
        f"{doc.page:02d}"
    )

    canvas.restoreState()


def document(path, title):

    return SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=48,
        rightMargin=48,
        topMargin=42,
        bottomMargin=55,
        title=title,
        author=AUTHOR
    )


# -------------------------------------------------
# LOAD VALIDATED ANALYTICAL RESULTS
# -------------------------------------------------

quality = json.loads(
    (REPORTS / "cleaning_summary.json").read_text()
)

economics = load(
    "unit_economics_day_vs_night.csv"
).set_index("hour_band")

day = economics.loc["Day"]
night = economics.loc["Night"]

cities = load(
    "night_city_profitability.csv"
).sort_values("margin_per_order")

groups = load(
    "experiment_group_summary.csv"
).set_index("experiment_group")

control = groups.loc["control"]
treatment = groups.loc["free_delivery"]

tests = load(
    "experiment_statistical_tests.csv"
).set_index("metric")

bootstrap = load(
    "experiment_ratio_bootstrap.csv"
).set_index("metric")

weekly = load(
    "experiment_weekly_effect.csv"
).sort_values("launch_week")

novelty = load(
    "experiment_novelty_test.csv"
).iloc[0]

models = load(
    "forecast_model_comparison.csv"
).sort_values("rank")

forecast = load("night_demand_forecast.csv")

answers = load("business_answers.csv")

audit = load("data_quality_audit.csv")

frequency_effect = (
    treatment["night_orders_per_user"]
    / control["night_orders_per_user"] - 1
) * 100

variable_margin = (
    night["net_revenue"]
    - night["rider_cost"]
    - night["packaging_cost"]
) / night["orders"]

import math

break_even = math.ceil(
    night["store_cost"] / variable_margin
)

growth_required = (
    break_even / night["orders"] - 1
) * 100

forecast_orders = forecast[
    "forecast_orders"
].sum()

forecast_margin = forecast[
    "forecast_contribution_margin"
].sum()

night_share = (
    night["orders"] / economics["orders"].sum()
) * 100

assert quality["validation_status"] == "PASSED"
assert len(answers) == 12
assert len(forecast) == 28

assert int(
    economics["orders"].sum()
) == quality["since_launch_orders"]


# -------------------------------------------------
# SHARED CFO MEMO
# -------------------------------------------------

def memo_content():

    effect = tests.loc["night_variable_margin"]

    return [
        p("EXECUTIVE DECISION MEMO", "Eyebrow"),
        heading("Optimize before scaling"),
        p(
            "<b>To:</b> CFO and Executive Leadership<br/>"
            "<b>From:</b> Vivek Kalyani, Data Analyst<br/>"
            "<b>Date:</b> 24 December 2026"
        ),
        sub("Recommendation"),
        p(
            "Do not expand the existing night-delivery model. "
            "Replace blanket free delivery with a controlled "
            "pricing experiment. Prioritize Bengaluru and Mumbai "
            "for profitability pilots."
        ),
        sub("Three evidence-based findings"),
        p(
            f"<b>1. Structural losses.</b> "
            f"{number(night['orders'])} night orders generated "
            f"{lakh(night['contribution_margin'])} in contribution "
            f"margin. Break-even requires approximately "
            f"{growth_required:.2f}% more orders under unchanged "
            "unit economics and fixed costs."
        ),
        p(
            f"<b>2. Subsidized growth.</b> Free delivery increased "
            f"night orders per assigned user by "
            f"{frequency_effect:.2f}%, but reduced night variable "
            f"margin by {inr(abs(effect['absolute_effect']))} "
            "per assigned user. The 95% confidence interval "
            f"for the signed effect is "
            f"[{effect['ci_lower']:.2f}, "
            f"{effect['ci_upper']:.2f}] INR."
        ),
        p(
            f"<b>3. Demand remains below break-even.</b> "
            f"The 28-day forecast from 22 November projects "
            f"{number(forecast_orders)} orders and "
            f"{lakh(forecast_margin)} contribution margin."
        ),
        sub("Execution plan"),
        table(
            ["Timing", "Management action"],
            [
                ["Immediate",
                 "Pause expansion; design controlled pricing test."],
                ["Next 14 days",
                 "Pilot basket thresholds and targeted incentives."],
                ["Next 30 days",
                 "Evaluate store coverage in Gurugram and Hyderabad."],
                ["Decision gate",
                 "Sustained positive margin with acceptable service."]
            ],
            [100, CONTENT_WIDTH - 100]
        ),
        sub("Key risks"),
        p(
            "Removing incentives may reduce demand. Store "
            "consolidation may affect service quality. Forecasts "
            "use only 56 historical nights and assume unchanged "
            "economics. Repeat purchasing alone does not establish "
            "a durable customer habit."
        ),
        source(
            "Zippto v1.1; unit economics, randomized experiment "
            "and demand forecast reports."
        )
    ]


# -------------------------------------------------
# PAGE 1: COVER
# -------------------------------------------------

story = []

story.extend([
    Spacer(1, 75),
    p(
        "INDIA AI OPEN 2026 | DATA ANALYST TRACK",
        "Eyebrow"
    ),
    p(
        "ZIPPTO<br/>Night Owl Delivery",
        "ReportTitle"
    ),
    p(
        "Profitability, Growth and Strategic "
        "Decision Intelligence",
        "SectionTitle"
    ),
    Spacer(1, 20),
    p(
        "An end-to-end analytical evaluation of "
        "midnight grocery delivery, promotional "
        "effectiveness and sustainable expansion."
    ),
    Spacer(1, 24),
    table(
        ["Project scope", "Analytical coverage"],
        [
            ["Raw transactions",
             number(quality["raw_rows"])],
            ["Cleaned delivered orders",
             number(quality["delivered_orders"])],
            ["Experiment population",
             number(groups["assigned_users"].sum())],
            ["Markets", "Four cities"],
            ["Technology",
             "Python, SQL, DuckDB, Streamlit, ML"]
        ]
    ),
    Spacer(1, 28),
    p(f"<b>Prepared by:</b> {AUTHOR}"),
    p("<b>Report date:</b> 24 December 2026"),
    p(
        f'<link href="{GITHUB}" color="#4F46E5">'
        "GitHub repository</link>"
    ),
    p(
        f'<link href="{DASHBOARD}" color="#4F46E5">'
        "Live intelligence dashboard</link>"
    ),
    PageBreak()
])


# -------------------------------------------------
# PAGE 2: EXECUTIVE SUMMARY
# -------------------------------------------------

story.extend([
    heading("01 | Executive summary"),
    sub("Business context"),
    p(
        "Zippto introduced midnight-to-4 AM delivery "
        "across four cities and randomly assigned half "
        "of its users to a free-delivery promotion. "
        "Management must determine whether growth "
        "justifies the operating losses."
    ),
    sub("Key findings"),
    table(
        ["Metric", "Result"],
        [
            ["Post-launch delivered orders",
             number(economics["orders"].sum())],
            ["Night orders", number(night["orders"])],
            ["Night order share", f"{night_share:.2f}%"],
            ["Night contribution margin",
             lakh(night["contribution_margin"])],
            ["Day margin per order",
             inr(day["margin_per_order"])],
            ["Night margin per order",
             inr(night["margin_per_order"])],
            ["Free-delivery frequency lift",
             f"{frequency_effect:.2f}%"],
            ["Night break-even order requirement",
             number(break_even)]
        ]
    ),
    sub("Strategic conclusion"),
    p(
        "Night delivery demonstrates meaningful customer "
        "demand but does not recover its operating costs. "
        "Free delivery increases purchasing frequency "
        "without demonstrating sustainable incremental "
        "profitability."
    ),
    figure("02_day_night_profitability.png", 185),
    source("unit_economics_day_vs_night.csv"),
    PageBreak()
])


# -------------------------------------------------
# PAGE 3: ARCHITECTURE
# -------------------------------------------------

story.extend([
    heading("02 | Data architecture"),
    p(
        "The project follows a reproducible analytical "
        "pipeline from raw transaction records to "
        "management decision support."
    ),
    table(
        ["Layer", "Implementation"],
        [
            ["Ingestion", "Official competition ZIP archive"],
            ["Data profiling", "Schema, null and duplicate checks"],
            ["Transformation", "Python and Pandas"],
            ["Storage", "Validated Parquet datasets"],
            ["Warehouse", "DuckDB analytical fact and dimension tables"],
            ["Business logic", "SQL views and analytical queries"],
            ["Statistical analysis", "Customer-level randomized experiment"],
            ["Machine learning", "Time-series demand forecasting"],
            ["Serving", "Streamlit and Plotly"],
            ["Deployment", "GitHub and automated cloud initialization"]
        ]
    ),
    sub("Analytical definitions"),
    p(
        "<b>Night:</b> 00:00 to 04:00 IST, "
        "with 04:00 excluded.<br/>"
        "<b>Launch:</b> 28 September 2026.<br/>"
        "<b>Data cutoff:</b> 22 November 2026.<br/>"
        "<b>Analysis population:</b> Cleaned delivered orders."
    ),
    sub("Financial definitions"),
    p(
        "Net GMV = GMV minus reconciled refunds.<br/>"
        "Net revenue = 22% of (GMV minus discount) "
        "plus delivery fee.<br/>"
        "Contribution margin = net revenue minus rider, "
        "packaging and applicable store-night costs."
    ),
    p(
        "Store-night costs are calculated using a separate "
        "ledger that includes nights with zero orders. "
        "Refunds reduce net GMV; the supplied cost-sheet "
        "definition is retained for net revenue."
    ),
    source("Competition dataset README and cost_sheet.json."),
    PageBreak()
])


# -------------------------------------------------
# PAGE 4: DATA QUALITY
# -------------------------------------------------

story.extend([
    heading("03 | Data quality and cleaning"),
    table(
        ["Issue", "Before", "After", "Removed"],
        [
            [
                row["issue"],
                number(row["affected_before"]),
                number(row["affected_after"]),
                number(row["rows_removed"])
            ]
            for _, row in audit.iterrows()
        ],
        [220, 90, 90, CONTENT_WIDTH - 400]
    ),
    Spacer(1, 8),
    figure("01_data_cleaning.png", 200),
    sub("Validation outcomes"),
    p(
        f"Delivered orders: "
        f"{number(quality['delivered_orders'])}. "
        f"Unmatched refunds: "
        f"{quality['unmatched_refunds']}. "
        "Customer, store and rider keys passed validation. "
        "Optional missing promo codes were retained."
    ),
    p(
        "Logical duplicates were identified after city and "
        "timestamp normalization. Negative refund records "
        "were linked to their original delivered orders."
    ),
    source("data_quality_audit.csv; cleaning_summary.json"),
    PageBreak()
])


# -------------------------------------------------
# PAGE 5: UNIT ECONOMICS
# -------------------------------------------------

story.extend([
    heading("04 | Unit economics"),
    table(
        ["Financial metric", "Day", "Night"],
        [
            ["Orders", number(day["orders"]),
             number(night["orders"])],
            ["Gross GMV", lakh(day["gross_gmv"]),
             lakh(night["gross_gmv"])],
            ["Discounts", lakh(day["discounts"]),
             lakh(night["discounts"])],
            ["Net revenue", lakh(day["net_revenue"]),
             lakh(night["net_revenue"])],
            ["Rider cost", lakh(day["rider_cost"]),
             lakh(night["rider_cost"])],
            ["Packaging", lakh(day["packaging_cost"]),
             lakh(night["packaging_cost"])],
            ["Store cost", lakh(day["store_cost"]),
             lakh(night["store_cost"])],
            ["Contribution margin",
             lakh(day["contribution_margin"]),
             lakh(night["contribution_margin"])]
        ]
    ),
    figure("04_night_margin_waterfall.png", 175),
    figure("03_city_profitability.png", 175),
    p(
        f"Hyderabad has the weakest night margin per order. "
        f"Portfolio break-even requires "
        f"{number(break_even)} night orders, assuming "
        "unchanged fixed costs and variable margin."
    ),
    source("Unit economics and city profitability reports."),
    PageBreak()
])


# -------------------------------------------------
# PAGE 6: BUSINESS QUESTIONS
# -------------------------------------------------

def readable_answer(raw):

    records = json.loads(raw)

    if isinstance(records, dict):
        records = [records]

    parts = []

    for record in records:

        fields = []

        for key, value in record.items():

            label = key.replace("_", " ")

            if isinstance(value, float):
                value = f"{value:,.4f}".rstrip("0").rstrip(".")

            elif isinstance(value, int):
                value = f"{value:,}"

            fields.append(f"{label}: {value}")

        parts.append("; ".join(fields))

    return " | ".join(parts)


story.extend([
    heading("05 | Business questions"),
    p(
        "All twelve competition questions are answered "
        "using reproducible SQL queries. The detailed "
        "answer table and executable queries are linked below."
    ),
    table(
        ["ID", "Question", "Result"],
        [
            [
                row["question_id"],
                row["question"],
                readable_answer(row["answer"])
            ]
            for _, row in answers.iterrows()
        ],
        [27, 155, CONTENT_WIDTH - 182]
    ),
    Spacer(1, 8),
    p(
        f'<link href="{GITHUB}/blob/main/reports/'
        'business_answers.md" color="#4F46E5">'
        "Complete answer table with SQL queries</link>",
        "SmallText"
    ),
    p(
        f'<link href="{GITHUB}/blob/main/sql/'
        '02_business_questions.sql" color="#4F46E5">'
        "Executable SQL source</link>",
        "SmallText"
    ),
    PageBreak()
])


# -------------------------------------------------
# PAGE 7: EXPERIMENT
# -------------------------------------------------

story.extend([
    heading("06 | Randomized experiment"),
    p(
        "The intention-to-treat analysis includes every "
        "assigned customer, including customers who placed "
        "no night orders."
    ),
    table(
        ["Metric", "Control", "Free delivery"],
        [
            ["Assigned users",
             number(control["assigned_users"]),
             number(treatment["assigned_users"])],
            ["Night conversion",
             f"{control['conversion_pct']:.2f}%",
             f"{treatment['conversion_pct']:.2f}%"],
            ["Night orders/user",
             f"{control['night_orders_per_user']:.4f}",
             f"{treatment['night_orders_per_user']:.4f}"],
            ["Night AOV", inr(control["night_aov"]),
             inr(treatment["night_aov"])],
            ["Night variable margin/order",
             inr(control["night_variable_margin_per_order"]),
             inr(treatment["night_variable_margin_per_order"])]
        ]
    ),
    sub("Statistical methodology"),
    p(
        "Customer-level Welch tests, 95% confidence "
        "intervals, Holm multiple-testing correction "
        "and 2,000 customer-level bootstrap iterations "
        "for ratio metrics were used."
    ),
    figure("06_financial_confidence_intervals.png", 205),
    p(
        f"Night frequency increased {frequency_effect:.2f}%. "
        "Conversion and AOV did not show statistically "
        "significant improvements. Night variable margin "
        "per assigned user declined significantly."
    ),
    p(
        "Allocated fixed-cost margin is descriptive; "
        "variable margin is more relevant for assessing "
        "incremental promotional economics."
    ),
    source("Experiment statistical and bootstrap reports."),
    PageBreak()
])


# -------------------------------------------------
# PAGE 8: CUSTOMER BEHAVIOUR
# -------------------------------------------------

story.extend([
    heading("07 | Customer behaviour"),
    sub("Novelty effect"),
    figure("05_experiment_novelty.png", 240),
    p(
        f"Relative frequency lift declined from "
        f"{weekly.iloc[0]['relative_lift_pct']:.2f}% "
        f"in week one to "
        f"{weekly.iloc[-1]['relative_lift_pct']:.2f}% "
        "in week eight."
    ),
    p(
        f"The late-versus-early treatment effect was "
        f"{novelty['absolute_effect']:.4f} orders per "
        "assigned user per week, with a 95% confidence "
        f"interval of [{novelty['ci_lower']:.4f}, "
        f"{novelty['ci_upper']:.4f}]."
    ),
    sub("Daytime spillover"),
    table(
        ["Metric", "Effect/user", "95% confidence interval"],
        [
            [
                metric.replace("_", " "),
                f"{tests.loc[metric, 'absolute_effect']:.4f}",
                f"[{tests.loc[metric, 'ci_lower']:.4f}, "
                f"{tests.loc[metric, 'ci_upper']:.4f}]"
            ]
            for metric in ["day_orders", "day_margin"]
        ]
    ),
    p(
        "No statistically significant daytime spillover "
        "was detected. This is not proof that spillover "
        "is absent. Repeat purchasing is descriptive "
        "and does not establish lasting habit formation."
    ),
    source("Weekly experiment, novelty and spillover reports."),
    PageBreak()
])


# -------------------------------------------------
# PAGE 9: FORECASTING
# -------------------------------------------------

story.extend([
    heading("08 | Demand forecasting"),
    p(
        "Three forecasting models were compared using "
        "expanding-window validation with three seven-day "
        "holdout periods. Recursive forecasting avoids "
        "using future actual observations as features."
    ),
    table(
        ["Model", "MAE", "RMSE", "WAPE"],
        [
            [
                row["model"],
                f"{row['mean_mae']:.2f}",
                f"{row['mean_rmse']:.2f}",
                f"{row['mean_wape_pct']:.2f}%"
            ]
            for _, row in models.iterrows()
        ]
    ),
    figure("07_demand_forecast.png", 205),
    figure("08_break_even_sensitivity.png", 170),
    p(
        f"Selected model: {models.iloc[0]['model']}. "
        f"Forecast demand: {number(forecast_orders)} orders. "
        f"Forecast margin: {lakh(forecast_margin)}."
    ),
    p(
        "Forecast horizon: 23 November to 20 December 2026, "
        "from the dataset cutoff. Error bands are illustrative "
        "rather than calibrated prediction intervals."
    ),
    source("Forecast model comparison and scenario reports."),
    PageBreak()
])


# -------------------------------------------------
# PAGE 10: DASHBOARD AND COPILOT
# -------------------------------------------------

story.extend([
    heading("09 | Intelligence platform"),
    p(
        "The deployed application provides six analytical "
        "workspaces for executive monitoring and exploration."
    ),
    table(
        ["Workspace", "Business capability"],
        [
            ["Executive Overview",
             "Orders, GMV, AOV, margin and service KPIs"],
            ["Profitability Intelligence",
             "Cost decomposition, city and store drill-down"],
            ["Experiment Lab",
             "Treatment effects and confidence intervals"],
            ["Customer Insights",
             "Repeat behaviour, refunds and service quality"],
            ["Demand Forecast",
             "Model results and financial scenario simulator"],
            ["Ask Zippto",
             "Natural-language retrieval of validated insights"]
        ]
    ),
    sub("Analytics copilot"),
    p(
        "Ask Zippto uses TF-IDF text representations "
        "and cosine similarity to retrieve predefined "
        "analytical answers from validated project reports."
    ),
    p(
        "It is a retrieval-based NLP assistant, not a "
        "generative language model or unrestricted SQL agent. "
        "Unsupported questions are rejected rather than "
        "answered with fabricated results."
    ),
    sub("Deployment"),
    p(
        "Streamlit Community Cloud initializes required "
        "data through the official competition archive. "
        "Raw and pseudonymized customer-level datasets "
        "are excluded from the public GitHub repository."
    ),
    p(
        f'<link href="{DASHBOARD}" color="#4F46E5">'
        "Open live dashboard</link>"
    ),
    p(
        f'<link href="{GITHUB}" color="#4F46E5">'
        "Explore reproducible source code</link>"
    ),
    PageBreak()
])


# -------------------------------------------------
# PAGE 11: CFO MEMO
# -------------------------------------------------

story.extend(memo_content())
story.append(PageBreak())


# -------------------------------------------------
# PAGE 12: AI JUDGMENT
# -------------------------------------------------

story.extend([
    heading("11 | AI judgment and limitations"),
    sub("How AI assisted"),
    p(
        "AI supported project planning, code drafting, "
        "debugging, analytical methodology and presentation. "
        "Execution and validation were performed against "
        "the supplied competition data."
    ),
    sub("An actual AI mistake"),
    p(
        "An AI-generated summary initially reported "
        "104,259 nonstandard city values. The executed "
        "data audit established the correct count of "
        f"{number(quality['raw_city_values_corrected'])}. "
        "The verified output replaced the incorrect estimate."
    ),
    sub("Verification controls"),
    p(
        "Duplicate reconciliation, timestamp normalization, "
        "dimension-key validation, refund matching, "
        "financial reconciliation, SQL answer checks "
        "and dashboard data assertions were used."
    ),
    sub("Analytical limitations"),
    p(
        "The dataset covers four cities and a limited "
        "observation period. Experiment findings apply "
        "to the assigned population. Fixed-cost allocations "
        "are not causal estimates of incremental costs."
    ),
    p(
        "Forecasting uses 56 historical nights and short "
        "validation horizons. The financial scenarios assume "
        "unchanged unit economics unless explicitly adjusted."
    ),
    p(
        "The retrieval-based copilot supports predefined "
        "analytical topics and cannot answer arbitrary "
        "combinations of filters."
    ),
    sub("Reproducibility and ownership"),
    p(
        "All reported findings should be traceable to "
        "the committed analytical scripts and source reports. "
        "AI assistance does not replace analyst accountability."
    ),
    p(
        f'<link href="{GITHUB}/blob/main/reports/'
        'ai_judgment.md" color="#4F46E5">'
        "Complete AI judgment documentation</link>"
    ),
    source("AI judgment documentation and validation reports.")
])


# -------------------------------------------------
# GENERATE PDF DOCUMENTS
# -------------------------------------------------

report_path = (
    REPORTS / "Zippto_Night_Owl_Analytics_Report.pdf"
)

memo_path = REPORTS / "CFO_Decision_Memo.pdf"

document(
    report_path,
    "Zippto Night Owl Analytics Report"
).build(
    story,
    onFirstPage=footer,
    onLaterPages=footer
)

document(
    memo_path,
    "Zippto CFO Decision Memo"
).build(
    memo_content(),
    onFirstPage=footer,
    onLaterPages=footer
)

for path in [report_path, memo_path]:

    assert path.exists()
    assert path.stat().st_size > 0

    print(
        f"CREATED: {path.name} "
        f"({path.stat().st_size / 1024:.1f} KB)"
    )

print("\nPDF GENERATION: PASS")
