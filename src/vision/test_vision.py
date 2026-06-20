# src/vision/test_detector.py
"""
Autonomous Vision Verification Script.
Evaluates the dynamically segmented BGR->HSV matrix across all sample clips.
"""

import json
from pathlib import Path
from detector import process_clip

VIDEO_DIR = Path("data/videos")
RULES_PATH = "outputs/compliance_rules.json"


def main():
    video_files = sorted(VIDEO_DIR.glob("*.mp4"))
    if not video_files:
        print(f"No video clips found in {VIDEO_DIR}")
        return

    print(f"\nExecuting Autonomous Vision Engine across {len(video_files)} clips...")
    print(f"{'Clip Filename':<40} | {'Class 0 (Walkway)':<18} | {'Class 1 (Intervention)':<18}")
    print("-" * 82)

    master_audit_log = []

    for video_path in video_files:
        try:
            records = process_clip(str(video_path), RULES_PATH)
            master_audit_log.extend(records)
        except Exception as e:
            print(f"{video_path.name:<40} | ERROR: {str(e)}")
            continue

        c0_fired = any(r["class_id"] == 0 for r in records)
        c1_fired = any(r["class_id"] == 1 for r in records)

        c0_status = "❌ VIOLATION (HIGH)" if c0_fired else "✅ Compliant"
        c1_status = "❌ VIOLATION (CRIT)" if c1_fired else "✅ Compliant"

        print(f"{video_path.name:<40} | {c0_status:<18} | {c1_status:<18}")

    print("\n" + "="*30 + " GENERATED AUDIT PAYLOAD " + "="*30)
    print(json.dumps(master_audit_log, indent=2))


if __name__ == "__main__":
    main()