# Factory Compliance & Alert Escalation System

An automated EHS compliance pipeline that parses a factory safety policy PDF, detects violations in video footage, classifies severity, routes alerts, and logs everything to a dashboard.

Built for the Genesys internship screening assessment.

---

## How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`yolov8n.pt` is included in the repo root so the app runs without needing to download weights.

**Process all clips and populate the database:**
```bash
python3 main.py --ingest
```

**Launch the dashboard:**
```bash
python3 main.py
```

You can also upload new video clips directly from the dashboard sidebar — they get processed and added to the database automatically.

---

## Repository Structure

```
.
├── compliance_policy.pdf       # source EHS policy manual
├── main.py                     # CLI entry point (ingest or launch dashboard)
├── requirements.txt
├── yolov8n.pt
├── data/videos/                # input video clips
├── outputs/
│   ├── compliance_rules.json   # rules extracted from the policy PDF
│   └── compliance_audit.db     # SQLite database
└── src/
    ├── nlp/                    # Module 1: policy parser
    │   ├── extractor.py        # pdfplumber text extraction
    │   ├── parser.py           # Groq LLM rule extraction
    │   └── validator.py        # Pydantic schema validation
    ├── vision/                 # Module 2: detection engine
    │   ├── detector.py
    │   └── test_vision.py
    ├── core/                   # Module 3: severity + escalation + reporting
    │   ├── severity.py
    │   ├── escalation.py
    │   └── reporter.py
    ├── db/
    │   └── database.py
    └── dashboard/
        └── app.py              # Streamlit dashboard
```

---

## Architecture

```
policy.pdf -> src/nlp -> compliance_rules.json -> src/core -> compliance_audit.db
                                ^                      ^              |
data/videos/*.mp4 -> src/vision/detector.py -----------+              v
                                                          src/dashboard/app.py
```

**NLP parser** -- pdfplumber extracts raw text from the policy PDF, then Groq (Llama 3.3 70B) extracts structured rules into `compliance_rules.json`. This file is the single source of truth -- detection, severity, and reporting all read from it instead of hardcoding rule names or thresholds. Keeping it as a committed JSON file (rather than just holding it in memory) makes it possible to check that the extracted rules actually match the policy text.

**Vision engine** -- detects violations in video clips using OpenCV and YOLOv8n. The walkway and machinery-bay zones are segmented automatically from the first frame of each clip using HSV color masking (green floor paint) rather than hardcoded or hand-clicked coordinates, so the system doesn't break if the camera angle shifts slightly. A yellow guide-line fit splits the frame into a transit corridor and a machinery bay; foot position (bottom-center of the person's bounding box) is checked against the corresponding zone mask to decide if someone is in violation.

**Severity, escalation, reporting** -- severity tier is looked up from `compliance_rules.json` per violation class. LOW/MEDIUM violations are logged to the database silently; HIGH/CRITICAL violations also trigger a real-time alert in the dashboard. Every violation gets a UUID, ISO 8601 timestamp, and is written to SQLite.

**Dashboard** -- Streamlit app with three views: live feed processing with a results panel, a real-time event stream, and a historical log with filtering and CSV/JSON export.

---

## What's Implemented, and What Isn't

This was built over roughly one day of available time, overlapping with my final semester exams. Given that constraint, I made a deliberate scoping decision rather than attempting all four violation classes at low confidence.

**Fully implemented: Safe Walkway Violation and Unauthorized Intervention.**

Both use YOLOv8n for person detection. The walkway and machinery-bay zones are segmented automatically per clip using HSV color masking instead of fixed coordinates, so detection doesn't depend on hardcoded pixel values that would break if the camera shifted. Safe Walkway Violation checks whether a person's foot position falls outside the auto-segmented walkway mask. Unauthorized Intervention checks whether a person standing in the machinery bay is wearing a green safety vest, using HSV color ratio on the upper body. Getting here took real iteration -- early versions with hardcoded zone coordinates produced consistent false positives, and the walkway itself turned out to be an irregular, branching shape rather than a single rectangle, which the color-mask approach handles more robustly than manually clicked polygons.

**Not implemented:  Opened Panel Cover, Forklift Overload.**
I did not build working vision detectors for these two. Each one needs either a custom-trained classifier (panel open/closed state, vest color under variable lighting) or much more reliable object detection than a generic pretrained YOLO model provides (YOLO has no concept of "forklift" or "electrical panel" -- it was misclassifying these as cars, trucks, and trains during testing). Building and validating that properly was not realistic in the time available without producing something unreliable and difficult to defend.

The rest of the system is built to handle all four classes generically, not just the one I implemented. `compliance_rules.json` contains rules for all four. Severity classification, escalation routing, the database schema, and the dashboard's filtering all work for any class_id -- they're not hardcoded to Class 0. Adding a working detector for the remaining three classes later is a matter of writing the vision logic in `src/vision/`; nothing else downstream needs to change.

I'd rather submit two detectors that have actually been tested and debugged against real footage than four that haven't.