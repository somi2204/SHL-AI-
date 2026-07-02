from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "shl_product_catalog.json"

KEY_TO_CODE = {
    "Ability & Aptitude": "A",
    "Assessment Exercises": "E",
    "Biodata & Situational Judgment": "B",
    "Competencies": "C",
    "Development & 360": "D",
    "Knowledge & Skills": "K",
    "Personality & Behavior": "P",
    "Simulations": "S",
}

NAME_FIXES_BY_SLUG = {
    "microsoft-excel-365-new": "Microsoft Excel 365 (New)",
}


def _slug_from_url(url: str) -> str:
    return url.rstrip("/").split("/")[-1]


def _clean_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _test_type(keys: list[str]) -> str:
    codes = [KEY_TO_CODE[key] for key in keys if key in KEY_TO_CODE]
    return ",".join(dict.fromkeys(codes)) or "K"


def _normalize_item(raw: dict[str, Any]) -> dict[str, Any]:
    link = raw.get("link", "")
    slug = _slug_from_url(link)
    name = NAME_FIXES_BY_SLUG.get(slug, _clean_space(raw.get("name", "")))
    keys = raw.get("keys") or []
    return {
        "entity_id": str(raw.get("entity_id", "")),
        "name": name,
        "url": link,
        "link": link,
        "slug": slug,
        "job_levels": raw.get("job_levels") or [],
        "languages": raw.get("languages") or [],
        "duration": _clean_space(raw.get("duration", "")),
        "remote": raw.get("remote", ""),
        "adaptive": raw.get("adaptive", ""),
        "description": _clean_space(raw.get("description", "")),
        "keys": keys,
        "test_type": _test_type(keys),
        "search_text": " ".join(
            [
                name,
                slug.replace("-", " "),
                _clean_space(raw.get("description", "")),
                " ".join(keys),
                " ".join(raw.get("job_levels") or []),
            ]
        ).lower(),
    }


@lru_cache(maxsize=1)
def load_catalog() -> list[dict[str, Any]]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return [_normalize_item(item) for item in data if item.get("status") == "ok"]


@lru_cache(maxsize=1)
def by_name() -> dict[str, dict[str, Any]]:
    return {item["name"].lower(): item for item in load_catalog()}


@lru_cache(maxsize=1)
def by_slug() -> dict[str, dict[str, Any]]:
    return {item["slug"]: item for item in load_catalog()}


def get_product(name: str) -> dict[str, Any]:
    product = by_name().get(name.lower())
    if not product:
        raise KeyError(f"Catalog product not found: {name}")
    return product


def get_by_slug(slug: str) -> dict[str, Any]:
    product = by_slug().get(slug)
    if not product:
        raise KeyError(f"Catalog product not found for slug: {slug}")
    return product


def recommendation_view(item: dict[str, Any]) -> dict[str, str]:
    return {"name": item["name"], "url": item["url"], "test_type": item["test_type"]}


def products(names: list[str]) -> list[dict[str, Any]]:
    return [get_product(name) for name in names]


def product_views(names: list[str]) -> list[dict[str, str]]:
    return [recommendation_view(item) for item in products(names)]
