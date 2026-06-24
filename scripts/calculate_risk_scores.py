"""
Recalculates risk scores for every employee and prints the result --
the fastest way to see the scoring engine actually work without needing
an API route or frontend yet.

Usage (project root, venv activated):
    python scripts/calculate_risk_scores.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.services.risk_scoring_service import RiskScoringService

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        service = RiskScoringService()
        results = service.recalculate_all()

        # Highest risk first -- this is the order an analyst dashboard would show.
        for r in sorted(results, key=lambda x: x.score, reverse=True):
            emp = r.employee
            print(f"{emp.employee_code} ({emp.full_name:<15}) "
                  f"score={r.score:>6.2f}  tier={r.risk_tier:<8}  "
                  f"breakdown={r.factor_breakdown}")
