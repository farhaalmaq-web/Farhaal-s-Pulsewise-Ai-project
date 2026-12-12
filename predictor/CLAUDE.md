# PulseWise: AI Based High BP Risk Screening Website

This file is the handoff for continuing work on this project. Read it fully before doing anything.

## How to work with me (the user)

- My name is Abdullah. I'm a Flutter developer, but **new to Python, Django and ML tooling**. I'm on **Windows**, using the **VS Code terminal** (PowerShell).
- Talk to me in **Roman Urdu mixed with English**, casual and direct. **Never use em dashes.**
- Go **one small step at a time**. Never assume basics: say exactly which file to open, where to click, what to type in the VS Code terminal.
- **Explain what every line of code does** in simple words, so I learn while building.
- After each step, **wait for my output or screenshot** before moving on.
- If you edit files yourself, still tell me what changed and why.
- This is a **semester project for an Artificial Intelligence course**. Keep it simple, working and demo friendly. Don't over engineer.

## The idea

A website where a user answers a few lifestyle questions and gets their **risk of having high blood pressure**, estimated by **my own trained ML model**. Final user flow:

**Risk Check → Future You (sliders) → Health Buddy (AI chat)**

1. **Risk Check** (done, needs a final run test): form → risk %, colored bar, top 3 reasons (from SHAP).
2. **Future You** (todo): sliders for weight, exercise, smoking, alcohol. Moving a slider instantly updates the risk without a page reload. Also shows a "body risk age" next to the real age.
3. **Health Buddy** (todo): chat box where the user asks about their own result. An LLM answers using the user's risk score and reasons as context.

## Environment

- Windows, Python **3.13.12**, virtual env in `venv/` (activate with `venv\Scripts\activate`)
- Project folder: `Desktop\ai project\PulseWire`
- Installed: `django`, `xgboost` (3.4.1), `scikit-learn`, `pandas`, `joblib`, `shap`
- Run: `python manage.py runserver` → http://127.0.0.1:8000/

## Current file structure

```
PulseWire/
├── manage.py
├── venv/
├── pulsewise/                  # Django project
│   ├── settings.py             # 'predictor' added to INSTALLED_APPS
│   └── urls.py                 # path("", include("predictor.urls"))
└── predictor/                  # Django app
    ├── ml/
    │   ├── bp_model.json       # trained XGBoost model
    │   └── bp_config.pkl       # {"features": [...], "threshold": 0.40}
    ├── ml_model.py             # loads model once, predict_risk(data) -> dict
    ├── forms.py                # RiskForm (age, gender, height_cm, weight_kg, smoke, alco, active)
    ├── views.py                # home view: GET shows form, POST predicts and renders result
    ├── urls.py                 # path("", views.home, name="home")
    └── templates/predictor/
        └── index.html          # form + result card, inline CSS
```

`predict_risk(data)` takes a dict like
`{"age": 50, "gender": 1, "height_cm": 170, "weight_kg": 90, "smoke": 0, "alco": 0, "active": 1}`
and returns
`{"risk_percent": 63.5, "high_risk": True, "bmi": 31.1, "reasons": [{"name": "Your weight (BMI)", "increases": True}, ...]}`.
This exact call was tested in the terminal and gave 63.5%, matching Colab.

## The ML model (already trained in Google Colab, do NOT retrain unless I ask)

- **Dataset:** Kaggle "Cardiovascular Disease dataset" by sulianova (`cardio_train.csv`, semicolon separated, 70,000 rows).
- **Cleaning:** kept `ap_hi` 80 to 250, `ap_lo` 40 to 160, `ap_hi > ap_lo`, height 120 to 220 cm, weight 30 to 200 kg → **68,608 rows**. Age converted from days to years.
- **Label:** `hypertension = 1` if `ap_hi >= 140` or `ap_lo >= 90` (WHO definition). 34% positive.
- **Features, in this exact order:** `["age_years", "male", "bmi", "smoke", "alco", "active"]`
  - `male`: 1 = male, 0 = female (dataset gender 2 = male)
  - `bmi` = weight_kg / (height_m)^2, computed by us, the user never enters BMI
  - `smoke`, `alco`, `active`: 0 or 1
- **Never** use `ap_hi` / `ap_lo` as features (they create the label = data leakage). `cholesterol` and `gluc` were dropped because users don't know lab values.
- **Model:** `XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, scale_pos_weight≈1.9, random_state=42)`, 80/20 stratified split.
- **Results:** ROC AUC 0.676 (Logistic Regression baseline also 0.676). Threshold lowered from 0.50 to **0.40**: recall 0.805, precision 0.420.
- **SHAP findings:** BMI is the strongest factor, then age, then male. Alcohol raises risk a little. Smoking is mixed/unclear in this dataset. `active` has a very small effect.
  - Important for Future You: the **weight slider** will move the risk the most. Exercise will barely move it. That's an honest model finding, not a bug.
  - SHAP compares each person to the dataset average (average age is about 53), so for a 50 year old, age can show as "lowers your risk".

## Next tasks, in order

### Task 1: Verify the Risk Check page runs
- The last step I was given was creating `index.html` and running `python manage.py migrate` then `runserver`. I haven't confirmed it works yet.
- Test with: age 50, Male, 170 cm, 90 kg, Smoke No, Alcohol No, Exercise Yes → expect about 63.5%, red bar, 3 reasons.
- Fix any errors (template path, CSRF, imports).

### Task 2: Future You (sliders, live update)
- Add a JSON endpoint, e.g. `POST /api/predict/`, that accepts the same fields as JSON and returns the `predict_risk` result plus the body risk age. Reuse `predict_risk`, don't duplicate model code.
- After a Risk Check result, show a "Future You" card on the same page:
  - Sliders/toggles start at the user's current values: **weight (kg)**, **exercise (yes/no)**, **smoking (yes/no)**, **alcohol (yes/no)**. Age, gender and height stay fixed.
  - Plain JavaScript `fetch` to the endpoint when a slider changes, **debounced** (about 300 ms), sending the CSRF token in the `X-CSRFToken` header.
  - Update the risk %, the bar and the reasons live, and show "Today you" vs "Future you" side by side, plus a message like "These changes could lower your risk by X%".
- **Body risk age** definition: the age at which a *healthy reference person* (same gender, BMI 22, non smoker, no alcohol, active) has the same model risk as the user. Compute by looping ages 18 to 100 for the reference person and taking the first age whose risk is greater than or equal to the user's risk (clamp to 18 and 100). Show: "Your real age: 50 · Your body risk age: 58".
- Keep it in plain HTML/CSS/JS inside the Django template (or `static/`). No React, no build tools.

### Task 3: Health Buddy (AI chat)
- Chat card on the same page, shown after a result.
- Backend endpoint, e.g. `POST /api/chat/`, receives the user's message and their current result (risk %, BMI, top reasons, inputs). The server calls the **Google Gemini API** (free tier) and returns the reply.
- **API key goes in a `.env` file** loaded with `python-dotenv`, read only on the server. Never put the key in HTML/JS. Add `.env` to `.gitignore`.
- Check the current official Gemini Python SDK docs for the right package and model name before writing code. Don't rely on memory for these.
- System prompt rules (also mention them in the report):
  - Answer only using the given result as context, in simple English or Urdu (match the user's language).
  - Never diagnose, never name medicines or doses.
  - If the user mentions chest pain, breathing trouble, severe headache, fainting or similar → tell them to see a doctor or emergency services immediately.
  - Always remind that PulseWise is a screening tool, not a diagnosis.
- Keep short chat history on the client (or in the Django session) so follow up questions work.

### Task 4: Polish for the demo
- Clean, modern, mobile friendly design (still simple CSS).
- Disclaimer visible on the page.
- `requirements.txt` with pinned versions (`pip freeze > requirements.txt`).
- Optional, only if time allows: deploy so it can be opened from a link in the presentation.

## Notes

- A project proposal already exists (written separately). It still says Flutter mobile app, NHANES dataset, a 130/80 label and sleep/salt sliders. The real build is now: **Django website, Kaggle cardio dataset, 140/90 label, sliders for weight/exercise/smoking/alcohol.** If I ask for report text, use the real build.
- The model is honest but not very strong (AUC 0.676) because it uses only 6 simple self reported inputs and no lab values or BP readings. Present that as a deliberate choice, not hide it.
