from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import numpy as np
from datetime import datetime


class AnomalyDetector:
    def __init__(self, model_path: str, rmse: float):
        self.model = joblib.load(model_path)
        self.rmse = rmse

        # thresholds based on RMSE
        self.normal_threshold = 1.5 * rmse
        self.anomaly_threshold = 3 * rmse

    def build_features(self):
        """Generate Year, Month, Day, Hour features using server timestamp."""
        now = datetime.now()
        return np.array([[now.year, now.month, now.day, now.hour]]), now

    def predict(self, value: float):
        """Predict expected consumption and classify anomaly."""
        features, timestamp = self.build_features()

        predicted = float(self.model.predict(features)[0])
        error = abs(value - predicted)

        # determine status
        if error < self.normal_threshold:
            status = "normal"
        elif error < self.anomaly_threshold:
            status = "suspicious"
        else:
            status = "anomaly"

        return {
            "timestamp": timestamp.isoformat(),
            "actual": value,
            "predicted": predicted,
            "error": error,
            "status": status,
        }


# -------- FastAPI App -------- #

app = FastAPI(title="Power Consumption Anomaly Detection API")

# load model once during startup
detector = AnomalyDetector(
    model_path="./app/models/xgb_model.pkl",
    rmse=1200
)


class ConsumptionInput(BaseModel):
    value: float


@app.post("/detect")
def detect_anomaly(data: ConsumptionInput):
    """
    Accepts only: {"value": number}
    Automatically uses current timestamp to evaluate anomaly.
    """
    return detector.predict(data.value)
