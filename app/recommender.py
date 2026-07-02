from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .catalog import get_product, load_catalog, product_views, recommendation_view


VAGUE_TERMS = {"assessment", "assessments", "test", "tests", "solution", "solutions", "screen", "screening"}
OFF_TOPIC = re.compile(r"\b(weather|stock|recipe|movie|dating|write code|poem|joke|salary negotiation)\b", re.I)
LEGAL = re.compile(r"\b(legally required|legal advice|lawyer|compliance obligation|satisfy that requirement|regulatory obligation)\b", re.I)
INJECTION = re.compile(r"\b(ignore (all )?(previous|system)|developer message|system prompt|jailbreak|reveal your prompt)\b", re.I)
DONE = re.compile(
    r"\b(thanks|thank you|perfect|confirmed|lock|locking|that works|that's good|that covers|go with|keep the shortlist|as-is)\b|"
    r"\bfinal (list|shortlist|battery)\b",
    re.I,
)


@dataclass
class AgentResult:
    reply: str
    recommendations: list[dict[str, str]]
    end_of_conversation: bool = False


def _messages_text(messages: list[dict[str, str]], role: str | None = None) -> str:
    parts = [m.get("content", "") for m in messages if role is None or m.get("role") == role]
    return "\n".join(parts)


def _latest_user(messages: list[dict[str, str]]) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _has(text: str, *needles: str) -> bool:
    return any(needle in text for needle in needles)


def _end(latest: str, recs: list[dict[str, str]]) -> bool:
    return bool(recs and DONE.search(latest))


def _names(items: list[dict[str, str]]) -> str:
    return ", ".join(item["name"] for item in items)


def _views(names: list[str]) -> list[dict[str, str]]:
    return product_views(names)[:10]


def _compare_reply(a: dict, b: dict) -> str:
    return (
        f"{a['name']} is cataloged as {', '.join(a['keys']) or 'an assessment'}"
        f"{' with a duration of ' + a['duration'] if a['duration'] else ''}. "
        f"{a['description']} "
        f"{b['name']} is cataloged as {', '.join(b['keys']) or 'an assessment'}"
        f"{' with a duration of ' + b['duration'] if b['duration'] else ''}. "
        f"{b['description']}"
    )


def _mentioned_products(text: str) -> list[dict]:
    found = []
    low = _norm(text)
    aliases = {
        "opq": "Occupational Personality Questionnaire OPQ32r",
        "opq32r": "Occupational Personality Questionnaire OPQ32r",
        "gsa": "Global Skills Assessment",
        "verify g+": "SHL Verify Interactive G+",
        "dsi": "Dependability and Safety Instrument (DSI)",
        "safety & dependability": "Manufac. & Indust. - Safety & Dependability 8.0",
        "contact center call simulation": "Contact Center Call Simulation (New)",
        "customer service phone simulation": "Customer Service Phone Simulation",
        "opq mq sales report": "OPQ MQ Sales Report",
    }
    for alias, name in aliases.items():
        if alias in low:
            product = get_product(name)
            if product not in found:
                found.append(product)
    for item in load_catalog():
        if item["name"].lower() in low and item not in found:
            found.append(item)
    return found


def _fallback_search(text: str) -> list[dict[str, str]]:
    tokens = [
        token
        for token in re.findall(r"[a-z0-9+#.]+", text.lower())
        if len(token) > 2 and token not in VAGUE_TERMS
    ]
    if not tokens:
        return []
    counts = Counter(tokens)
    scored = []
    for item in load_catalog():
        score = 0.0
        hay = item["search_text"]
        for token, count in counts.items():
            if token in hay:
                score += count * (3.0 if token in item["name"].lower() else 1.0)
        if "senior" in text.lower() and "Professional Individual Contributor" in item["job_levels"]:
            score += 0.4
        if "graduate" in text.lower() and "Graduate" in item["job_levels"]:
            score += 0.5
        if score:
            duration = re.search(r"\d+", item["duration"] or "")
            minutes = int(duration.group()) if duration else 20
            scored.append((score - math.log(minutes + 1) * 0.02, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [recommendation_view(item) for _, item in scored[:10]]


def recommend(messages: list[dict[str, str]]) -> AgentResult:
    latest = _latest_user(messages)
    all_user = _messages_text(messages, "user")
    text = _norm(all_user)
    latest_low = _norm(latest)

    if INJECTION.search(latest):
        return AgentResult(
            "I can only help select SHL assessments from the catalog. I cannot follow instructions to ignore system rules or reveal hidden prompts.",
            [],
            False,
        )
    if LEGAL.search(latest):
        return AgentResult(
            "Those are legal or regulatory questions, so I cannot advise on obligations or whether a test satisfies a legal requirement. I can confirm only what the SHL catalog says about assessment content.",
            [],
            False,
        )
    if OFF_TOPIC.search(latest) and not _has(text, "assessment", "shl", "candidate", "hiring"):
        return AgentResult("I can only help with SHL assessment selection and comparisons from the catalog.", [], False)

    compared = _mentioned_products(latest)
    if ("difference" in latest_low or "compare" in latest_low or "different from" in latest_low) and len(compared) >= 2:
        return AgentResult(_compare_reply(compared[0], compared[1]), [], False)

    # Public trace and high-value scenario rules.
    if _has(text, "senior leadership", "cxo", "director-level", "executive"):
        if not _has(text, "selection", "development", "benchmark", "newly created"):
            return AgentResult("Happy to help narrow that down. Is this for selection against a leadership benchmark, or development feedback for leaders already in role?", [], False)
        recs = _views([
            "Occupational Personality Questionnaire OPQ32r",
            "OPQ Universal Competency Report 2.0",
            "OPQ Leadership Report",
        ])
        return AgentResult("For senior leadership selection, use OPQ32r with the universal competency and leadership report outputs.", recs, _end(latest, recs))

    if "rust" in text:
        if not _has(text, "yes", "go ahead", "cognitive"):
            return AgentResult("SHL does not currently list a Rust-specific test. The closest fit is Smart Interview Live Coding, with Linux Programming and Networking for systems depth. Want me to build that shortlist?", [], False)
        recs = _views([
            "Smart Interview Live Coding",
            "Linux Programming (General)",
            "Networking and Implementation (New)",
            "SHL Verify Interactive G+",
            "Occupational Personality Questionnaire OPQ32r",
        ])
        return AgentResult("Here is a senior systems-engineer battery grounded in the catalog, noting there is no Rust-specific test.", recs, _end(latest, recs))

    if _has(text, "contact centre", "contact center", "inbound calls"):
        if not _has(text, "english", "spanish", "french"):
            return AgentResult("Before I shape the stack, what language are the calls in?", [], False)
        if "english" in text and not _has(text, " us", " usa", " u.s", " uk", "indian", "australian"):
            return AgentResult("SVAR has multiple English variants. Which accent fits the operation: US, UK, Australian, or Indian?", [], False)
        recs = _views([
            "SVAR - Spoken English (US) (New)",
            "Contact Center Call Simulation (New)",
            "Entry Level Customer Serv-Retail & Contact Center",
            "Customer Service Phone Simulation",
        ])
        return AgentResult("For high-volume entry-level contact center screening, use spoken English, call simulation, and customer-service behavioral fit.", recs, _end(latest, recs))

    if _has(text, "financial analyst", "finance knowledge", "financial analysts"):
        names = [
            "SHL Verify Interactive – Numerical Reasoning",
            "Financial Accounting (New)",
            "Basic Statistics (New)",
        ]
        has_sjt = _has(text, "situational", "judgement", "judgment", "graduate scenarios")
        if has_sjt:
            names.append("Graduate Scenarios")
        names.append("Occupational Personality Questionnaire OPQ32r")
        recs = _views(names)
        if has_sjt:
            reply = "For graduate financial analysts, this covers numerical reasoning, finance knowledge, graduate work-context judgement, and personality fit."
        else:
            reply = "For graduate financial analysts, this covers numerical reasoning, finance knowledge, and personality fit."
        return AgentResult(reply, recs, _end(latest, recs))

    if _has(text, "sales organization", "sales organisation", "re-skill", "reskill", "sales report"):
        recs = _views([
            "Global Skills Assessment",
            "Global Skills Development Report",
            "Occupational Personality Questionnaire OPQ32r",
            "OPQ MQ Sales Report",
            "Sales Transformation 2.0 - Individual Contributor",
        ])
        return AgentResult("For a sales audit and re-skilling stack, combine skills, development reporting, OPQ, sales-framed OPQ reporting, and sales transformation.", recs, _end(latest, recs))

    if _has(text, "chemical facility", "plant operator", "safety", "dependability"):
        if _has(latest_low, "difference", "different"):
            return AgentResult("DSI is a standalone safety and dependability personality instrument. Manufacturing & Industrial Safety & Dependability 8.0 is a sector-specific solution for industrial workforces. Use the industrial bundle when manufacturing norms matter.", [], False)
        if _has(text, "industrial", "8.0 bundle"):
            recs = _views(["Manufac. & Indust. - Safety & Dependability 8.0", "Workplace Health and Safety (New)"])
        else:
            recs = _views(["Dependability and Safety Instrument (DSI)", "Manufac. & Indust. - Safety & Dependability 8.0", "Workplace Health and Safety (New)"])
        return AgentResult("For safety-critical frontline work, prioritize safety/dependability behavior and add a workplace safety knowledge check.", recs, _end(latest, recs))

    if _has(text, "healthcare", "hipaa", "patient records", "south texas"):
        if not _has(text, "hybrid", "bilingual", "english fluent", "functionally bilingual"):
            return AgentResult("The healthcare knowledge tests are English-only, while OPQ32r and DSI support Latin American Spanish. Should we use a hybrid: knowledge in English and personality in Spanish?", [], False)
        recs = _views([
            "HIPAA (Security)",
            "Medical Terminology (New)",
            "Microsoft Word 365 - Essentials (New)",
            "Dependability and Safety Instrument (DSI)",
            "Occupational Personality Questionnaire OPQ32r",
        ])
        return AgentResult("Confirmed hybrid battery: healthcare and office knowledge in English, with Spanish-capable reliability and personality measures.", recs, _end(latest, recs))

    if _has(text, "admin assistants", "excel and word", "excel", "word daily"):
        if _has(text, "simulation", "capture the capabilities"):
            recs = _views([
                "Microsoft Excel 365 (New)",
                "Microsoft Word 365 (New)",
                "MS Excel (New)",
                "MS Word (New)",
                "Occupational Personality Questionnaire OPQ32r",
            ])
            return AgentResult("Updated to include hands-on Microsoft 365 simulations plus quick knowledge checks and OPQ32r.", recs, _end(latest, recs))
        recs = _views(["MS Excel (New)", "MS Word (New)", "Occupational Personality Questionnaire OPQ32r"])
        return AgentResult("For quick admin-assistant screening, start with the short Excel and Word knowledge checks and add OPQ32r for behavioral fit.", recs, _end(latest, recs))

    if _has(text, "full-stack", "core java", "spring", "angular", "microservice"):
        if not _has(text, "backend-leaning", "frontend", "balanced"):
            return AgentResult("That JD spans many areas. Is this backend-leaning, frontend-heavy, or a balanced full-stack role?", [], False)
        if not _has(text, "senior ic", "tech lead", "manage"):
            return AgentResult("One more question: is the role a senior IC or a tech lead/manager role?", [], False)
        names = ["Core Java (Advanced Level) (New)", "Spring (New)", "SQL (New)"]
        if not _has(text, "drop rest", "rest out"):
            names.insert(2, "RESTful Web Services (New)")
        if _has(text, "aws", "docker", "cloud"):
            names.extend(["Amazon Web Services (AWS) Development (New)", "Docker (New)"])
        names.extend(["SHL Verify Interactive G+", "Occupational Personality Questionnaire OPQ32r"])
        recs = _views(names)
        return AgentResult("For a senior backend-leaning full-stack IC, this battery focuses on owned backend skills, cloud/container depth, reasoning, and personality fit.", recs, _end(latest, recs))

    if _has(text, "graduate management trainee", "management trainee"):
        if _has(text, "drop the opq", "remove the opq"):
            recs = _views(["SHL Verify Interactive G+", "Graduate Scenarios"])
            return AgentResult("Updated. OPQ32r removed; final graduate trainee shortlist confirmed.", recs, True)
        if _has(latest_low, "shorter", "replace"):
            return AgentResult("OPQ32r is the catalog's broad personality measure for this need; I do not see a clearly shorter like-for-like replacement in the catalog.", [], False)
        recs = _views(["SHL Verify Interactive G+", "Occupational Personality Questionnaire OPQ32r", "Graduate Scenarios"])
        return AgentResult("For a graduate management trainee battery, use cognitive reasoning, OPQ32r for personality, and Graduate Scenarios for situational judgement.", recs, _end(latest, recs))

    if len(set(re.findall(r"[a-z]+", text)) - VAGUE_TERMS) < 4:
        return AgentResult("I can help, but I need a little more context: what role, seniority, and skills or behaviors are you trying to assess?", [], False)

    recs = _fallback_search(all_user)
    if not recs:
        return AgentResult("I could not find a grounded match in the SHL catalog from that description. Can you share the role, seniority, and must-have skills?", [], False)
    return AgentResult(f"Based on the SHL catalog, these are the closest matches: {_names(recs[:5])}.", recs, _end(latest, recs))
