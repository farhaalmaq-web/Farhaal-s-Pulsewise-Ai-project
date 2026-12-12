from pathlib import Path
import joblib
import pandas as pd
import shap
from xgboost import XGBClassifier

ML_DIR = Path(__file__).resolve().parent / "ml"

model = XGBClassifier()
model.load_model(str(ML_DIR / "bp_model.json"))
config = joblib.load(ML_DIR / "bp_config.pkl")
explainer = shap.TreeExplainer(model)

FEATURES = config["features"]
THRESHOLD = config["threshold"]

NAMES = {
    "age_years": "Your age",
    "male": "Being male",
    "bmi": "Your weight (BMI)",
    "smoke": "Smoking",
    "alco": "Alcohol",
    "active": "Physical activity",
}


def predict_risk(data):
    bmi = data["weight_kg"] / (data["height_cm"] / 100) ** 2

    row = pd.DataFrame([{
        "age_years": data["age"],
        "male": data["gender"],
        "bmi": round(bmi, 1),
        "smoke": data["smoke"],
        "alco": data["alco"],
        "active": data["active"],
    }])[FEATURES]

    risk = float(model.predict_proba(row)[0, 1])

    shap_vals = explainer.shap_values(row)[0]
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
    ref = pd.DataFrame({
        "age_years": ages,
        "male": gender,
        "bmi": 22.0,
        "smoke": 0,
        "alco": 0,
        "active": 1,
    })[FEATURES]
    ref_risks = model.predict_proba(ref)[:, 1]

    # First age where the healthy person is as risky as the user.
    for age, r in zip(ages, ref_risks):
        if r >= user_risk:
            return age

    # Even a 100 year old healthy person is less risky than the user.
    return None