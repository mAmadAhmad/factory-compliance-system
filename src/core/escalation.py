# src/core/escalation.py
"""
Module 3: Escalation Pipeline

Executes programmatic operational workflow routing tied to risk severity tiers.
Routes events to persistent DB logs silently or triggers real-time UI alerts.
"""

from typing import Tuple


def route_violation(severity_tier: str) -> Tuple[str, bool]:
    """
    Executes mandatory binary routing rules based on risk severity:
    - LOW / MEDIUM: Write persistent database log only (No real-time alert).
    - HIGH / CRITICAL: Trigger real-time alert AND persistent database log.

    Returns:
        Tuple containing (escalation_action_description, trigger_strobe_alert)
    """
    if severity_tier in ["HIGH", "CRITICAL", "CRIT"]:
        action_desc = "Real-time alert triggered + Persistent DB log"
        trigger_alert = True
    else:
        action_desc = "Logged to persistent database silently"
        trigger_alert = False

    return action_desc, trigger_alert