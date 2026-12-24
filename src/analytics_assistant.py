
"""
Ask Zippto
Grounded Natural-Language Analytics Assistant
"""

from pathlib import Path
import json

import pandas as pd

from sklearn.feature_extraction.text import (
    TfidfVectorizer
)
from sklearn.metrics.pairwise import (
    cosine_similarity
)

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


# ==================================================
# 1. KNOWLEDGE BASE
# ==================================================

KNOWLEDGE = {

    "profitability": [
        "Is night delivery profitable",
        "Are nights profitable",
        "How much money are we losing at night",
        "What is night contribution margin",
        "Night operating loss"
    ],

    "worst_city": [
        "Which city has worst night profitability",
        "Which city has lowest margin per order",
        "Worst performing city",
        "Most negative contribution per order"
    ],

    "best_city": [
        "Which city has best night profitability",
        "Which city is closest to break even",
        "Best performing city",
        "Highest night margin per order"
    ],

    "largest_loss": [
        "Which city has largest total loss",
        "Highest absolute night loss",
        "Which city loses most money in total"
    ],

    "experiment": [
        "Does free delivery work",
        "What is the effect of free delivery",
        "Compare control and treatment",
        "AB testing results",
        "Is the experiment statistically significant"
    ],

    "novelty": [
        "What is the novelty effect",
        "Does promotional lift decline",
        "Is free delivery sustainable",
        "Does promotion create lasting habits",
        "Weekly treatment effect"
    ],

    "repeat": [
        "What is the night repeat rate",
        "How many customers order again",
        "Customer retention",
        "Repeat purchasing behaviour"
    ],

    "forecast": [
        "Forecast night demand",
        "How many orders are predicted",
        "Next four weeks demand forecast",
        "Random forest prediction",
        "Forecasted contribution margin"
    ],

    "break_even": [
        "How many orders to break even",
        "What is the break even threshold",
        "How much demand growth is required",
        "Break even orders"
    ],

    "comparison": [
        "Compare day and night performance",
        "Day versus night",
        "Compare daytime and nighttime",
        "Day night unit economics"
    ],

    "refunds": [
        "What is the refund rate",
        "Compare day and night refunds",
        "Refund performance",
        "How much GMV was refunded"
    ],

    "delivery": [
        "What is on time delivery rate",
        "Compare delivery performance",
        "Delivery service quality",
        "Which hour band delivers faster"
    ],

    "spillover": [
        "What is daytime spillover",
        "Does free delivery increase daytime orders",
        "Daytime experiment impact",
        "Does night promotion affect daytime demand"
    ],

    "recommendation": [
        "Should Zippto expand night delivery",
        "What should the CFO do",
        "Business recommendation",
        "What is the final decision",
        "Should we continue free delivery"
    ],

    "quality": [
        "How was data cleaned",
        "How many duplicates were removed",
        "Data quality issues",
        "How many UTC timestamps",
        "How many test orders were removed"
    ]
}


# ==================================================
# 2. NLP ENGINE
# ==================================================

questions = []
intents = []

for intent, examples in KNOWLEDGE.items():

    for example in examples:

        questions.append(example)
        intents.append(intent)


vectorizer = TfidfVectorizer(
    lowercase=True,
    stop_words="english",
    ngram_range=(1, 2),
    sublinear_tf=True
)

question_matrix = vectorizer.fit_transform(
    questions
)


def detect_intent(question):

    query = vectorizer.transform([question])

    scores = cosine_similarity(
        query,
        question_matrix
    )[0]

    index = scores.argmax()

    return intents[index], float(scores[index])


# ==================================================
# 3. REPORT RETRIEVAL
# ==================================================

def load_report(filename):

    return pd.read_csv(REPORTS / filename)


def money(value):

    if value < 0:
        return f"-₹{abs(value):,.2f}"

    return f"₹{value:,.2f}"


def response(text, source, table=None):

    return {
        "answer": text,
        "source": source,
        "table": table
    }


# ==================================================
# 4. BUSINESS ANSWERS
# ==================================================

def retrieve_answer(intent):

    economics = load_report(
        "unit_economics_day_vs_night.csv"
    )

    day = economics.loc[
        economics["hour_band"].eq("Day")
    ].iloc[0]

    night = economics.loc[
        economics["hour_band"].eq("Night")
    ].iloc[0]

    if intent == "profitability":

        return response(
            f"Night delivery is loss-making. "
            f"It generated {int(night['orders']):,} "
            f"delivered orders and a contribution "
            f"margin of "
            f"{money(night['contribution_margin'])}. "
            f"Contribution per order was "
            f"{money(night['margin_per_order'])}.",
            "unit_economics_day_vs_night.csv"
        )

    if intent in [
        "worst_city",
        "best_city",
        "largest_loss"
    ]:

        city = load_report(
            "unit_economics_by_city.csv"
        )

        city = city.loc[
            city["hour_band"].eq("Night")
        ].copy()

        if intent == "worst_city":

            selected = city.sort_values(
                "margin_per_order"
            ).iloc[0]

            criterion = "lowest margin per order"

        elif intent == "largest_loss":

            selected = city.sort_values(
                "contribution_margin"
            ).iloc[0]

            criterion = "largest total contribution loss"

        else:

            selected = city.sort_values(
                "margin_per_order",
                ascending=False
            ).iloc[0]

            criterion = "highest margin per order"

        return response(
            f"{selected['city']} has the "
            f"{criterion} among the four cities. "
            f"Its contribution per order is "
            f"{money(selected['margin_per_order'])}, "
            f"with total contribution of "
            f"{money(selected['contribution_margin'])}.",
            "unit_economics_by_city.csv",
            city[[
                "city",
                "orders",
                "contribution_margin",
                "margin_per_order"
            ]].round(2)
        )

    if intent == "experiment":

        summary = load_report(
            "experiment_group_summary.csv"
        )

        tests = load_report(
            "experiment_statistical_tests.csv"
        )

        control = summary.loc[
            summary["experiment_group"].eq("control")
        ].iloc[0]

        treatment = summary.loc[
            summary["experiment_group"].eq(
                "free_delivery"
            )
        ].iloc[0]

        lift = 100 * (
            treatment["night_orders_per_user"]
            / control["night_orders_per_user"]
            - 1
        )

        effect = tests.loc[
            tests["metric"].eq(
                "night_variable_margin"
            )
        ].iloc[0]

        return response(
            f"Free delivery increased night order "
            f"frequency by {lift:.2f}%, but changed "
            f"variable contribution per assigned user "
            f"by {money(effect['absolute_effect'])}. "
            f"The 95% confidence interval for the "
            f"margin effect is "
            f"{money(effect['ci_lower'])} to "
            f"{money(effect['ci_upper'])}. "
            f"Both frequency and variable margin "
            f"effects were statistically significant "
            f"after Holm correction.",
            "experiment_group_summary.csv; "
            "experiment_statistical_tests.csv",
            summary
        )

    if intent == "novelty":

        weekly = load_report(
            "experiment_weekly_effect.csv"
        ).sort_values("launch_week")

        first = weekly.iloc[0]
        last = weekly.iloc[-1]

        return response(
            f"Promotional lift declined from "
            f"{first['relative_lift_pct']:.2f}% "
            f"in week one to "
            f"{last['relative_lift_pct']:.2f}% "
            f"in week eight. "
            f"The early-to-late decline was "
            f"statistically significant. "
            f"This suggests a temporary novelty "
            f"effect, but does not establish behaviour "
            f"after the promotion ends.",
            "experiment_weekly_effect.csv; "
            "experiment_novelty_test.csv",
            weekly
        )

    if intent == "repeat":

        answers = load_report(
            "business_answers.csv"
        )

        return response(
            "The post-launch night repeat rate "
            "was 85.72%. Of 8,968 customers who "
            "placed at least one night order, "
            "7,687 placed two or more. "
            "This measures repeat purchasing, "
            "not proven long-term habit.",
            "business_answers.csv — Question 8"
        )

    if intent == "forecast":

        forecast = load_report(
            "night_demand_forecast.csv"
        )

        comparison = load_report(
            "forecast_model_comparison.csv"
        ).sort_values("rank")

        best = comparison.iloc[0]

        return response(
            f"The {best['model']} model forecasts "
            f"{forecast['forecast_orders'].sum():,.0f} "
            f"night orders over 28 days. "
            f"Mean validation WAPE was "
            f"{best['mean_wape_pct']:.2f}%. "
            f"Projected contribution is "
            f"{money(forecast['forecast_contribution_margin'].sum())}. "
            f"The forecast covers 23 November to "
            f"20 December 2026 and assumes "
            f"unchanged operating economics.",
            "night_demand_forecast.csv; "
            "forecast_model_comparison.csv"
        )

    if intent == "break_even":

        import math

        variable = (
            night["contribution_margin"]
            + night["store_cost"]
        ) / night["orders"]

        if variable <= 0:

            return response(
                "Demand growth alone cannot achieve "
                "break-even with non-positive variable margin.",
                "unit_economics_day_vs_night.csv"
            )

        required = math.ceil(
            night["store_cost"] / variable
        )

        growth = 100 * (
            required / night["orders"] - 1
        )

        return response(
            f"Across the eight-week period, "
            f"approximately {required:,} night orders "
            f"are required to break even. "
            f"That represents {growth:.2f}% growth "
            f"over actual demand, assuming unchanged "
            f"fixed costs and variable margin.",
            "unit_economics_day_vs_night.csv"
        )

    if intent == "comparison":

        return response(
            f"Daytime contribution per order is "
            f"{money(day['margin_per_order'])}, "
            f"compared with "
            f"{money(night['margin_per_order'])} "
            f"at night. Night operations are "
            f"loss-making despite positive "
            f"daytime contribution.",
            "unit_economics_day_vs_night.csv",
            economics[[
                "hour_band",
                "orders",
                "aov",
                "net_gmv",
                "contribution_margin",
                "margin_per_order"
            ]].round(2)
        )

    if intent == "refunds":

        return response(
            f"Daytime refund rate is "
            f"{day['refund_rate_pct']:.2f}%, "
            f"compared with "
            f"{night['refund_rate_pct']:.2f}% "
            f"at night. Refund rate is calculated "
            f"as refunded GMV divided by gross GMV.",
            "unit_economics_day_vs_night.csv"
        )

    if intent == "delivery":

        return response(
            "Night on-time delivery is 80.31%, "
            "compared with 66.58% during daytime. "
            "Night operations have better on-time "
            "performance despite weaker profitability.",
            "business_answers.csv — Question 5"
        )

    if intent == "spillover":

        spillover = load_report(
            "daytime_spillover.csv"
        )

        orders = spillover.loc[
            spillover["metric"].eq("day_orders")
        ].iloc[0]

        return response(
            f"Daytime order frequency increased "
            f"by {orders['relative_lift_pct']:.2f}%, "
            f"but the effect was not statistically "
            f"significant "
            f"(p = {orders['p_value']:.4f}). "
            f"There is insufficient evidence "
            f"that daytime spillover compensates "
            f"for night promotion losses.",
            "daytime_spillover.csv",
            spillover
        )

    if intent == "recommendation":

        return response(
            "Do not expand night delivery under "
            "the current operating model. "
            "Replace blanket free delivery with "
            "controlled pricing experiments. "
            "Pilot profitability improvements in "
            "Bengaluru and Mumbai, and review "
            "store coverage in Gurugram and Hyderabad. "
            "Expand only after sustained positive "
            "contribution and acceptable service quality.",
            "cfo_decision_memo.md"
        )

    if intent == "quality":

        with open(
            REPORTS / "cleaning_summary.json"
        ) as file:

            quality = json.load(file)

        return response(
            f"The pipeline processed "
            f"{quality['raw_rows']:,} raw rows, "
            f"removed "
            f"{quality['total_duplicates_removed']:,} "
            f"duplicate rows and "
            f"{quality['test_orders_removed']:,} "
            f"test orders. "
            f"It identified "
            f"{quality['raw_utc_rows']:,} UTC rows "
            f"and retained "
            f"{quality['delivered_orders']:,} "
            f"delivered orders.",
            "cleaning_summary.json"
        )

    return response(
        "This question is not supported.",
        None
    )


# ==================================================
# 5. PUBLIC ASSISTANT FUNCTION
# ==================================================

def ask_zippto(question):

    if not question or not question.strip():

        return response(
            "Please enter a business question.",
            None
        )

    intent, score = detect_intent(question)

    if score < 0.30:

        result = response(
            "I could not confidently match your "
            "question to a supported analytical topic. "
            "Try asking about profitability, city "
            "performance, free delivery, repeat rate, "
            "refunds, forecasting or break-even demand.",
            None
        )

        result["intent"] = "unknown"
        result["similarity"] = score

        return result

    result = retrieve_answer(intent)

    result["intent"] = intent
    result["similarity"] = score

    return result


# ==================================================
# 6. LOCAL TEST
# ==================================================

if __name__ == "__main__":

    examples = [
        "Is night delivery profitable?",
        "Which city has worst night profitability?",
        "Which city has largest total loss?",
        "Does free delivery work?",
        "What is the novelty effect?",
        "What is the night repeat rate?",
        "Forecast night demand",
        "How many orders to break even?",
        "Compare day and night performance",
        "What is the refund rate?",
        "What is on time delivery rate?",
        "What is daytime spillover?",
        "Should Zippto expand night delivery?",
        "How many duplicates were removed?",
        "What is the capital of France?"
    ]

    for question in examples:

        result = ask_zippto(question)

        print("\n" + "=" * 60)
        print("QUESTION:", question)
        print("INTENT:", result.get("intent"))
        print(
            "SIMILARITY:",
            round(result.get("similarity", 0), 3)
        )
        print("ANSWER:", result["answer"])
        print("SOURCE:", result["source"])

    print("\nASSISTANT SMOKE TEST COMPLETED")
