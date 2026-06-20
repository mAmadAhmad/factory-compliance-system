# src/dashboard/app.py
"""
Module 5: Operations Dashboard (With Live Optical & Policy Ingestion)

Provides an executive interface for facility overseers to upload new video feeds,
recompile governing EHS policy PDFs on the fly, track alerts, and export ledgers.
"""

import streamlit as st
import pandas as pd
import json
import time
from pathlib import Path
import sqlite3
import subprocess
import sys

# Ensure local modules can be resolved when invoked via `streamlit run`
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from src.db.database import fetch_audit_logs, init_db
from src.vision.detector import process_clip
from src.core.reporter import generate_compliance_report

# Initialize persistent SQLite tables on boot
init_db()

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="KMP Operations | EHS Compliance Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for the simulated hardware strobe notification
st.markdown("""
<style>
@keyframes strobe {
    0% { background-color: #ff0000; color: white; }
    50% { background-color: #4a0000; color: white; }
    100% { background-color: #ff0000; color: white; }
}
.strobe-alert {
    animation: strobe 0.8s infinite;
    padding: 15px;
    border-radius: 8px;
    text-align: center;
    font-weight: 900;
    font-size: 20px;
    letter-spacing: 1.5px;
    margin-bottom: 20px;
}
</style>
""", unsafe_allow_html=True)


# --- SIDEBAR: ASSET INGESTION & TELEMETRY ---
with st.sidebar:
    st.image("https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?auto=format&fit=crop&w=600&q=80", caption="KAFAOGLU METAL PLASTIK A.S.")
    
    st.markdown("### 📥 1. Optical Feed Ingestion")
    video_dir = Path("data/videos")
    video_dir.mkdir(parents=True, exist_ok=True)
    
    # Drag and Drop zone for new factory footage
    uploaded_mp4 = st.file_uploader("Upload New Footage (.mp4)", type=["mp4"], help="Video will be staged to data/videos/ and selected automatically.")
    
    if uploaded_mp4 is not None:
        # Resolve the BytesIO RAM trap: save physically to disk
        disk_path = video_dir / uploaded_mp4.name
        with open(disk_path, "wb") as f:
            f.write(uploaded_mp4.getbuffer())
        st.success(f"Successfully staged `{uploaded_mp4.name}`!")

    # Locate available video assets on disk
    available_mp4s = sorted([f.name for f in video_dir.glob("*.mp4")])
    
    # Auto-snap the dropdown to the newly uploaded file if one was just dropped
    default_index = available_mp4s.index(uploaded_mp4.name) if (uploaded_mp4 and uploaded_mp4.name in available_mp4s) else 0
    selected_clip = st.selectbox("🎞️ Select Active Stream", available_mp4s, index=default_index if available_mp4s else 0)
    
    st.markdown("---")
    
    st.markdown("### 📜 2. Governing Policy Manual")
    
    # Drag and Drop zone for an updated EHS Compliance PDF
    uploaded_pdf = st.file_uploader("Upload / Overwrite Policy (.pdf)", type=["pdf"], help="Overwrites root compliance_policy.pdf and re-runs Phase 1 NLP parser.")
    
    if uploaded_pdf is not None:
        with st.spinner("Overwriting root manual & invoking LLM Parser..."):
            root_pdf_path = Path("compliance_policy.pdf")
            with open(root_pdf_path, "wb") as f:
                f.write(uploaded_pdf.getbuffer())
            
            # Execute Phase 1 NLP Parser in an isolated shell to prevent Streamlit thread collisions
            # NOTE: If your main NLP runner script is named differently, update "src.nlp.parser" below!
            try:
                result = subprocess.run([sys.executable, "-m", "src.nlp.parser"], capture_output=True, text=True)
                if result.returncode == 0:
                    st.success("Governing Policy overwritten & JSON Schema recompiled!")
                else:
                    st.error("PDF saved, but NLP re-parsing threw an exception. Check terminal logs.")
            except Exception as e:
                st.error(f"Subprocess execution failed: {str(e)}")

    with st.expander("🔍 Inspect Active JSON Policy Schema"):
        rules_path = Path("outputs/compliance_rules.json")
        if rules_path.exists():
            with open(rules_path, "r") as f:
                st.json(json.load(f))
        else:
            st.warning("Policy schema uncompiled. Please upload a valid EHS PDF above.")

    st.markdown("---")
    st.caption("Active Core: Llama-3.3-70B NLP / YOLOv8n Anisotropic Vision / SQLite Store")


# --- MAIN INTERFACE: THREE FUNCTIONAL VIEWS ---
st.title("🛡️ EHS Real-Time Compliance & Escalation Center")
st.caption("Authoritative Regulatory Manual: KMP-OHS-POL-001 | Active Zone: Manufacturing Floor Bay 1")

tab_monitor, tab_stream, tab_history = st.tabs([
    "📺 View A: Live Feed Monitor", 
    "⚡ View B: Alert Timeline Stream", 
    "📚 View C: Historical Log & Export"
])


# ==========================================
# VIEW A: LIVE FEED MONITOR
# ==========================================
with tab_monitor:
    st.markdown("### Optical Monitoring & Automated Triage")
    
    col_player, col_hud = st.columns([6, 4])
    
    with col_player:
        if selected_clip:
            video_path = video_dir / selected_clip
            st.video(str(video_path))
            
            if st.button("🚀 Process Feed & Evaluate Compliance", type="primary", use_container_width=True):
                with st.spinner("Executing Anisotropic Dilation & fitting Huber Regressions..."):
                    # 1. Execute Vision Engine
                    raw_detections = process_clip(str(video_path))
                    
                    # 2. Pipe into Core triage, saving to SQLite
                    st.session_state["current_reports"] = [generate_compliance_report(d) for d in raw_detections]
                    time.sleep(0.5) 
                    st.rerun()

    with col_hud:
        st.markdown("#### Real-Time Telemetry HUD")
        reports = st.session_state.get("current_reports", None)
        
        if reports is None:
            st.info("👈 Select a feed and engage the evaluation engine to render telemetry.")
        elif len(reports) == 0:
            st.success("🟢 STATUS: COMPLIANT | Zero safety deviations observed in optical stream.")
            st.metric("Risk Score", "0 / 100", "-100% Nominal")
        else:
            strobe_active = any(r["_trigger_alert"] for r in reports)
            
            if strobe_active:
                st.markdown('<div class="strobe-alert">🚨 CRITICAL ESCALATION: STROBE / SIREN ACTIVATED 🚨</div>', unsafe_allow_html=True)
                st.caption("Hardware route: Strobe pin 4 High | Message dispatched to live SSE / WebSocket queue.")

            for idx, r in enumerate(reports):
                with st.container(border=True):
                    tier_color = "🔴" if r["severity"] == "CRITICAL" else ("🟠" if r["severity"] == "HIGH" else "🟡")
                    st.markdown(f"**{tier_color} Detected Infraction #{idx+1}**")
                    st.markdown(f"**Classification:** `{r['behavior_class']}`")
                    st.markdown(f"**Timestamp:** `{r['clip_id']} @ {r.get('timestamp_sec', 'N/A')}s`")
                    st.markdown(f"**Policy Grounding:** `{r['policy_rule_ref']}`")
                    st.write(f"*{r['event_description']}*")
                    st.info(f"**Action Executed:** {r['escalation_action']}")


# ==========================================
# VIEW B: ALERT TIMELINE STREAM
# ==========================================
with tab_stream:
    st.markdown("### Real-Time Incident Pager Stream")
    st.caption("Displays an immutable, near-real-time chronological stream of factory compliance events.")
    
    if st.button("🔄 Refresh Telemetry Stream"):
        st.rerun()
        
    stream_logs = fetch_audit_logs(limit=15)
    
    if not stream_logs:
        st.info("The historical audit database is currently empty.")
    else:
        for log in stream_logs:
            with st.container(border=True):
                c1, c2, c3 = st.columns([2, 6, 2])
                with c1:
                    st.markdown(f"**{log['severity']}**")
                    st.caption(log['timestamp'][11:19]) 
                with c2:
                    st.markdown(f"**{log['behavior_class']}** (`{log['zone']}`)")
                    st.write(log['event_description'])
                with c3:
                    st.caption(f"Ref: {log['policy_rule_ref']}")
                    st.caption(log['clip_id'])


# ==========================================
# VIEW C: HISTORICAL LOG & EXPORT
# ==========================================
with tab_history:
    st.markdown("### Immutable Facility Audit Ledger")
    
    f_col1, f_col2 = st.columns(2)
    with f_col1:
        s_filter = st.selectbox("Filter by Severity Tier", ["ALL", "LOW", "MEDIUM", "HIGH", "CRITICAL"])
    with f_col2:
        b_filter = st.selectbox("Filter by Behavior Category", [
            "ALL", 
            "Safe Walkway Violation", 
            "Unauthorized Intervention", 
            "Opened Panel Cover", 
            "Carrying Overload with Forklift"
        ])
    
    raw_sql_data = fetch_audit_logs(
        severity_filter=None if s_filter == "ALL" else s_filter,
        behavior_filter=None if b_filter == "ALL" else b_filter,
        limit=500
    )
    
    if not raw_sql_data:
        st.warning("No records matched the selected query parameters.")
    else:
        df_audit = pd.DataFrame(raw_sql_data)
        display_cols = ["timestamp", "severity", "behavior_class", "zone", "clip_id", "policy_rule_ref", "escalation_action"]
        st.dataframe(df_audit[display_cols], use_container_width=True, hide_index=True)
        
        st.markdown("#### Programmatic Record Export")
        e_col1, e_col2, e_col3 = st.columns(3)
        
        with e_col1:
            csv_payload = df_audit.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export Audit Ledger (CSV)",
                data=csv_payload,
                file_name="kmp_compliance_audit.csv",
                mime="text/csv",
                use_container_width=True
            )
            
        with e_col2:
            json_payload = df_audit.to_json(orient="records", indent=2)
            st.download_button(
                label="📥 Export Audit Ledger (JSON)",
                data=json_payload,
                file_name="kmp_compliance_audit.json",
                mime="application/json",
                use_container_width=True
            )

        with e_col3:
            st.button("🖨️ Transmit to EHS Compliance Officer", disabled=True, use_container_width=True)