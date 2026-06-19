# Factory Compliance & Alert Escalation System

## Problem
Factory safety relies heavily on manual monitoring and disjointed systems. Safety guidelines exist as unstructured text (PDFs), while the actual monitoring happens via raw video feeds. There is a missing link between the written safety policy and real-time visual enforcement.

## Solution
An end-to-end automated compliance pipeline that bridges natural language understanding, computer vision, and operational workflows. The system autonomously reads a safety policy, watches security footage, detects behavioral violations, and routes alerts based on severity.

## What It Does NOT Do
* It does not rely on hardcoded, manually transcribed safety rules.
* It does not act as a flawless, production-ready object detection model (the focus is on the end-to-end system architecture).
* It does not handle audio processing or multi-camera stitching.

## Core User Flow
1. **System Initialization:** The system parses the official compliance PDF to extract rules and severity matrices.
2. **Video Ingestion:** System processes raw `.mp4` factory footage.
3. **Detection & Triage:** Vision models detect violations against the extracted rules; the system classifies risk severity (LOW, MED, HIGH, CRITICAL).
4. **Escalation:** HIGH/CRIT events trigger real-time UI alerts; LOW/MED events are silently logged.
5. **Auditing:** All events are permanently written to a database and accessible via an operations dashboard.

## Tech Stack
* **NLP / Policy Parsing:** `pdfplumber`, Groq (Llama-3.3-70b-versatile), Pydantic
* **Computer Vision:** OpenCV (Pipeline in progress)
* **Backend / Storage:** SQLite (Pipeline in progress)
* **Frontend / Dashboard:** Streamlit (Pipeline in progress)

---

## Development Phases

### ✅ Phase 1: Policy Parser (NLP)
**Status:** Completed
**Directory:** `src/nlp/`

**Objective:** Extract actionable detection rules and severity mappings dynamically from the `compliance_policy.pdf` without manually hardcoding strings.

**Implementation Details:**
* **Extraction:** Uses `pdfplumber` for deterministic, clean raw-text extraction from the PDF.
* **LLM Processing:** Feeds text to Groq API (`llama-3.3-70b-versatile`) to map textual indicators (e.g., "WARNING" vs. "CRITICAL SAFETY NOTICE") to severity tiers.
* **Validation:** Enforces strict output structure using `Pydantic`. If the LLM hallucinates or misses keys, the validation fails.
* **Output:** Generates a single source of truth: `outputs/compliance_rules.json`. This file drives the downstream Vision and Routing modules.

**Rationale for approach:** Using an LLM provides the flexibility to understand messy prose, but pairing it with `Pydantic` guarantees the deterministic JSON structure required by the rest of the software pipeline. Writing the output to a JSON file (rather than holding it in memory) provides an auditable paper trail proving the rules are faithful to the source document.

---

### 🚧 Phase 2: Detection Engine (Computer Vision)
*Pending implementation...*

### 🚧 Phase 3: Automation & Escalation Logic
*Pending implementation...*

### 🚧 Phase 4: Operations Dashboard
*Pending implementation...*