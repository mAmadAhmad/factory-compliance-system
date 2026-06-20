# src/core/reporter.py
"""
Module 4: Automated Report Generation

Autonomously produces structured, immutable compliance records for every detected
violation, bridging the Vision Engine, Severity Matrix, and Escalation Pipeline.
"""

import uuid
from datetime import datetime, timezone
from typing import Dict, Any
from src.core.severity import classify_severity
from src.core.escalation import route_violation
from src.db.database import insert_audit_record


# src/core/reporter.py

def generate_compliance_report(raw_detection: Dict[str, Any]) -> Dict[str, Any]:
    class_id = raw_detection["class_id"]
    severity = classify_severity(class_id)
    escalation_action, trigger_alert = route_violation(severity)

    event_id = str(uuid.uuid4())
    iso_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = {
        "event_id": event_id,
        "timestamp": iso_timestamp,
        "timestamp_sec": raw_detection["timestamp_sec"],  # <--- ADD THIS ONE LINE
        "clip_id": raw_detection["clip_id"],
        "zone": raw_detection["zone"],
        "behavior_class": raw_detection["behavior_class"],
        "policy_rule_ref": raw_detection["policy_rule_ref"],
        "event_description": raw_detection["event_description"],
        "severity": severity,
        "escalation_action": escalation_action,
        "_trigger_alert": trigger_alert
    }

    insert_audit_record(report)
    return report
    