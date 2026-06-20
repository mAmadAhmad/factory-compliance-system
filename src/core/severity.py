# src/core/severity.py
"""
Module 2: Severity Categorization Matrix

Evaluates the operational hazard context of each detected violation and assigns
a risk severity tier (LOW, MED, HIGH, CRIT) dynamically derived from policy rules.
"""

import json
from pathlib import Path
from typing import Dict

RULES_PATH = Path("outputs/compliance_rules.json")


def _load_severity_schema() -> Dict[int, str]:
    """Indexes severity tiers dynamically from parsed NLP compliance rules."""
    if not RULES_PATH.exists():
        raise FileNotFoundError(f"Authoritative rules missing at {RULES_PATH}")

    with open(RULES_PATH, "r") as f:
        data = json.load(f)

    # Dictionary comprehension mapping class_id -> severity_tier
    return {rule["class_id"]: rule.get("severity_tier", "HIGH") for rule in data.get("rules", [])}


def classify_severity(class_id: int) -> str:
    """
    Assigns the regulatory risk tier based on Phase 1 policy extraction.
    - Class 0 (Safe Walkway Violation) -> HIGH
    - Class 1 (Unauthorized Intervention) -> CRITICAL
    """
    schema = _load_severity_schema()
    return schema.get(class_id, "HIGH")