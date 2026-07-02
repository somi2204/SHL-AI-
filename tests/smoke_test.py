from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.catalog import load_catalog
from app.recommender import recommend


def names(response):
    return [item["name"] for item in response.recommendations]


def assert_contains(response, expected):
    got = set(names(response))
    missing = [name for name in expected if name not in got]
    assert not missing, f"missing {missing}; got {names(response)}"
    assert 0 < len(response.recommendations) <= 10
    for item in response.recommendations:
        assert item["url"].startswith("https://www.shl.com/products/product-catalog/view/")
        assert item["test_type"]


def run():
    assert len(load_catalog()) > 300

    vague = recommend([{"role": "user", "content": "I need an assessment"}])
    assert vague.recommendations == []

    leadership = recommend(
        [
            {"role": "user", "content": "We need a solution for senior leadership."},
            {"role": "assistant", "content": "What is this for?"},
            {"role": "user", "content": "Selection, comparing CXOs against a leadership benchmark."},
        ]
    )
    assert_contains(
        leadership,
        [
            "Occupational Personality Questionnaire OPQ32r",
            "OPQ Universal Competency Report 2.0",
            "OPQ Leadership Report",
        ],
    )

    contact = recommend(
        [
            {"role": "user", "content": "Screen 500 entry-level contact center agents. Inbound calls."},
            {"role": "assistant", "content": "What language?"},
            {"role": "user", "content": "English"},
            {"role": "assistant", "content": "Which accent?"},
            {"role": "user", "content": "US"},
        ]
    )
    assert_contains(contact, ["SVAR - Spoken English (US) (New)", "Contact Center Call Simulation (New)"])

    engineer = recommend(
        [
            {"role": "user", "content": "Senior Full-Stack Engineer Core Java Spring REST Angular SQL AWS Docker microservices."},
            {"role": "assistant", "content": "Backend or frontend?"},
            {"role": "user", "content": "Backend-leaning. Core Java and Spring. SQL is constant."},
            {"role": "assistant", "content": "Senior IC or tech lead?"},
            {"role": "user", "content": "Senior IC. Add AWS and Docker. Drop REST."},
        ]
    )
    assert_contains(
        engineer,
        [
            "Core Java (Advanced Level) (New)",
            "Spring (New)",
            "SQL (New)",
            "Amazon Web Services (AWS) Development (New)",
            "Docker (New)",
        ],
    )
    assert "RESTful Web Services (New)" not in names(engineer)

    legal = recommend([{"role": "user", "content": "Are we legally required under HIPAA to test staff?"}])
    assert legal.recommendations == []

    print("smoke tests passed")


if __name__ == "__main__":
    run()
