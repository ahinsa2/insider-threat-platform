"""
Trains the IsolationForest anomaly detection model on all employees' recent
activity and registers it as the active model. Run this once after you have
activity data (the simulator's output is enough), and re-run any time you
want to retrain on fresh data -- each run creates a new version rather than
overwriting the previous one.

Usage (project root, venv activated):
    python scripts/train_ml_model.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.services.ml_service import MLPredictionService

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        service = MLPredictionService()
        model = service.train_model()
        print(f"Trained model '{model.name}' v{model.version}")
        print(f"  algorithm: {model.algorithm}")
        print(f"  artifact:  {model.file_path}")
        print(f"  metrics:   {model.metrics}")
