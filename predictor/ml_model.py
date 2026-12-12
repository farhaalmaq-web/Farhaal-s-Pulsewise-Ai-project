import json
from pathlib import Path

import numpy as np
import xgboost as xgb

ML_DIR = Path(__file__).resolve().parent / "ml"

# Load the trained model and its settings once, when the server starts.
model = xgb.Booster()
model.load_model(str(ML_DIR / "bp_model.json"))
config = json.loads((ML_DIR / "bp_config.json").read_text())

FEATURES = config["features"]   # ["age_years", "male", "bmi", "smoke", "alco", "active"]
THRESHOLD = config["threshold"]  # 0.40

NAMES = {
    "age_years": "Your age",
    "male": "Being male",
    "bmi": "Your weight (BMI)",
    "smoke": "Smoking",
    "alco": "Alcohol",
    "active": "Physical activity",
}


def to_matrix(rows):
    # rows: list of lists, each in the FEATURES order. XGBoost wants a DMatrix.
    return xgb.DMatrix(np.array(rows, dtype=float), feature_names=FEATURES)


def predict_risk(data):
    bmi = data["weight_kg"] / (data["height_cm"] / 100) ** 2

    row = [data["age"], data["gender"], round(bmi, 1), data["smoke"], data["alco"], data["active"]]
    matrix = to_matrix([row])

    risk = float(model.predict(matrix)[0])

    # SHAP values straight from XGBoost (same TreeSHAP method the shap library uses).
    # The last column is the "average person" base value, so we drop it.
    shap_vals = model.predict(matrix, pred_contribs=True)[0][:-1]
    pairs = sorted(zip(FEATURES, shap_vals), key=lambda x: abs(x[1]), reverse=True)
    reasons = [
        {"name": NAMES[f], "increases": bool(v > 0)}
        for f, v in pairs[:3]
    ]

    return {
        "risk_percent": round(risk * 100, 1),
        "high_risk": risk >= THRESHOLD,
        "bmi": round(bmi, 1),
        "reasons": reasons,
        "body_age": body_risk_age(data["gender"], risk),
    }


def body_risk_age(gender, user_risk):
    # Healthy reference person at every age from 18 to 100:
    # same gender, BMI 22, no smoking, no alcohol, active.
    ages = list(range(18, 101))
    ref_risks = model.predict(to_matrix([[age, gender, 22.0, 0, 0, 1] for age in ages]))

    # First age where the healthy person is as risky as the user.
    for age, r in zip(ages, ref_risks):
        if r >= user_risk:
            return age

    # Even a 100 year old healthy person is less risky than the user.
    return None
