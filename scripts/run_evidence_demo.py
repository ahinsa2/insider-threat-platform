"""
Attaches a sample evidence file to the closed Marcus Webb investigation,
verifies it's intact, then simulates someone tampering with the file
directly on disk after collection -- and shows verification catch it.

This also deliberately demonstrates the limitation of DB-only hashing: the
hash itself lives in the same database as everything else, so this script
is NOT yet proof against an attacker who can edit the database directly.
That's the gap the next phase (blockchain) closes.

Usage (project root, venv activated):
    python scripts/run_evidence_demo.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.models.investigation import Investigation
from app.models.role import Role
from app.models.user import User
from app.services.evidence_service import EvidenceService

SAMPLE_CONTENT = """Exported Activity Report
Employee: Marcus Webb (EMP004)
Period: last 30 days

Summary:
- 22 after-hours access events
- 11 USB events, total volume 26800 MB
- 11 sensitive resource accesses (source_code_repo, payroll_db, finance_reports)

Conclusion: pattern consistent with planned data exfiltration.
"""

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        admin = User.query.join(Role).filter(Role.name == "admin").first()
        if not admin:
            print("No admin user found -- run scripts/seed_roles_and_admin.py first.")
            sys.exit(1)

        investigation = (
            Investigation.query.filter_by(status="closed").first()
            or Investigation.query.first()
        )
        if not investigation:
            print("No investigation found -- run scripts/run_investigation_demo.py first.")
            sys.exit(1)

        # Simulate an investigator downloading/exporting a report and now
        # attaching it as evidence -- this file starts out completely outside
        # the evidence storage folder, same as a real exported file would.
        sample_path = os.path.join("instance", "sample_evidence_export.txt")
        with open(sample_path, "w") as f:
            f.write(SAMPLE_CONTENT)

        service = EvidenceService()
        evidence = service.attach_evidence(
            investigation_id=investigation.id,
            uploaded_by=admin.id,
            source_file_path=sample_path,
            original_filename="activity_report_EMP004.txt",
        )
        print(f"Attached evidence #{evidence.id}: {evidence.file_name}")
        print(f"  stored at: {evidence.file_path}")
        print(f"  sha256:    {evidence.sha256_hash}")

        result = service.verify_evidence(evidence.id)
        print(f"\nVerification immediately after attaching: {result['status']}")

        # Simulate tampering: someone edits the *stored* evidence file
        # directly on disk after it was already collected and hashed.
        with open(evidence.file_path, "a") as f:
            f.write("\n[secretly altered after collection]")

        tampered_result = service.verify_evidence(evidence.id)
        print(f"\nVerification after simulated tampering: {tampered_result['status']}")
        print(f"  recorded hash: {tampered_result['recorded_hash']}")
        print(f"  current hash:  {tampered_result['current_hash']}")
