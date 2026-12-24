
import math

import pytest

from src.analytics_assistant import ask_zippto


SUPPORTED_QUESTIONS = [
    (
        "Which city is closest to profitability?",
        "best_city"
    ),
    (
        "Is the promotion sustainable?",
        "novelty"
    ),
    (
        "How many orders do we need to break even?",
        "break_even"
    ),
]


@pytest.mark.parametrize(
    "question,expected_intent",
    SUPPORTED_QUESTIONS
)
def test_supported_intents(
    question,
    expected_intent
):

    result = ask_zippto(question)

    assert isinstance(result, dict)

    assert result["intent"] == expected_intent

    assert result["answer"].strip()

    assert result["source"]

    assert result["similarity"] >= 0.30


@pytest.mark.parametrize(
    "question",
    [
        "What is the capital of France?",
        "What is the capital of India?",
        "Mumbai week 3 night revenue"
    ]
)
def test_unsupported_questions(question):

    result = ask_zippto(question)

    assert isinstance(result, dict)

    assert result["answer"].strip()

    assert result["similarity"] < 0.30


@pytest.mark.parametrize(
    "question",
    [
        "Which city is closest to profitability?",
        "Is the promotion sustainable?",
        "How many orders do we need to break even?",
        "What is the capital of France?"
    ]
)
def test_response_structure(question):

    result = ask_zippto(question)

    required_keys = {
        "answer",
        "source",
        "intent",
        "similarity"
    }

    assert required_keys.issubset(result)

    assert isinstance(result["answer"], str)


@pytest.mark.parametrize(
    "question",
    [
        "Which city is closest to profitability?",
        "Is the promotion sustainable?",
        "How many orders do we need to break even?",
        "What is the capital of France?"
    ]
)
def test_similarity_range(question):

    result = ask_zippto(question)

    similarity = result["similarity"]

    assert math.isfinite(similarity)

    assert -1e-9 <= similarity <= 1.000001


def test_best_city_answer():

    result = ask_zippto(
        "Which city is closest to profitability?"
    )

    answer = result["answer"].lower()

    assert "bengaluru" in answer

    assert "1.77" in answer


def test_break_even_answer():

    result = ask_zippto(
        "How many orders do we need to break even?"
    )

    answer = result["answer"].replace(",", "")

    assert "42308" in answer


def test_deterministic_response():

    question = "Is the promotion sustainable?"

    first = ask_zippto(question)

    second = ask_zippto(question)

    assert first["answer"] == second["answer"]

    assert first["intent"] == second["intent"]

    assert first["similarity"] == pytest.approx(
        second["similarity"]
    )
