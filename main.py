# main.py
"""
Master Application Orchestrator

Acts as the primary execution entry point for the KMP Factory Compliance System.
Provides headless batch ingestion for video assets and programmatic dashboard launching.
"""

import argparse
import subprocess
import sys
from pathlib import Path


def boot_dashboard():
    """Programmatically invokes the Streamlit web server in the current environment."""
    print("🚀 Engaging KMP Executive Operations Dashboard...")
    dashboard_script = Path("src/dashboard/app.py")
    
    if not dashboard_script.exists():
        print(f"❌ Critical Error: Dashboard entry point missing at {dashboard_script}")
        sys.exit(1)
        
    # Execute streamlit via the active Python binary to prevent virtualenv escape
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(dashboard_script)])


def execute_batch_ingestion():
    """Headless optical ingestion routine to pre-seed the persistent SQLite ledger."""
    print("📦 Commencing headless batch evaluation of factory optical streams...\n")
    
    from src.db.database import init_db
    from src.vision.detector import process_clip
    from src.core.reporter import generate_compliance_report

    # Ensure SQL tables are initialized
    init_db()
    
    video_dir = Path("data/videos")
    if not video_dir.exists():
        print(f"❌ Video asset folder missing at {video_dir}")
        sys.exit(1)

    mp4_files = sorted(list(video_dir.glob("*.mp4")))
    if not mp4_files:
        print("⚠️ Zero MP4 feeds discovered in data/videos/. Aborting ingestion.")
        return

    print(f"Discovered {len(mp4_files)} raw video assets. Firing vision tensors...")
    
    total_infractions = 0
    for video_path in mp4_files:
        print(f"  -> Ingesting feed: [{video_path.name}]...")
        try:
            # 1. Optical Detection Layer
            raw_detections = process_clip(str(video_path))
            
            # 2. Triage & Audit Layer
            for detection in raw_detections:
                generate_compliance_report(detection)
                total_infractions += 1
                
        except Exception as e:
            print(f"     ❌ Pipeline failure on {video_path.name}: {str(e)}")

    print(f"\n✅ Batch Ingestion Complete. Committed {total_infractions} immutable audit rows to SQLite.")


def main():
    parser = argparse.ArgumentParser(
        description="KAFAOGLU METAL PLASTIK EHS Compliance & Escalation Suite",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "--ingest", 
        action="store_true", 
        help="Execute headless batch processing of all video feeds into the SQLite audit store"
    )
    
    args = parser.parse_args()

    if args.ingest:
        execute_batch_ingestion()
    else:
        # Default fallback action for reviewers typing standard `python main.py`
        boot_dashboard()


if __name__ == "__main__":
    main()