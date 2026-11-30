# Diabetes and Prediabetes Risk Calculator

DA 591 Data Science and Analytic Practicum, Group 4 (Kiruok Fancy, Izuchukwu Mac-Anthony, Edwin Mutwo),
The Catholic University of America.

A Streamlit app in three screens (a welcome page, a five-step questionnaire with a progress tracker, and the result)
that estimates, from 21 BRFSS 2015 survey answers, the probability of reporting no diabetes,
prediabetes or diabetes, raises a screening flag with the decision rule chosen in RQ1, and explains each estimate
with exact SHAP values.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. To publish it, push this folder to GitHub and deploy `app.py` on
Streamlit Community Cloud (Python 3.11 or later).

To rebuild the model and rerun the checks (needs scikit-learn 1.9.1 and pytest):

```bash
DA591_DATA=path/to/diabetes_012_health_indicators_BRFSS2015.csv python build/export_model.py
DA591_DATA=path/to/diabetes_012_health_indicators_BRFSS2015.csv python -m pytest -q tests
```

The export rebuilds a byte-identical model file.

## Contents

| File | Purpose |
|---|---|
| `app.py` | The user interface |
| `risk_model.py` | Input coding, prediction, flag, explanations (no Streamlit code, so it can be tested) |
| `model/final_xgb.json` | The final model: untreated XGBoost, 241 trees (depth 4, min child weight 10, column share 1.0) |
| `model/config.json` | Normalization (log-BMI mean 3.322882, SD 0.209691), decision weights (1, 27.5238, 3.1748), survey base rates, test-set performance and percentile tables |
| `assets/cua_logo.png` | University logo shown in the header |
| `.streamlit/config.toml` | Theme (CUA red) |

## How answers are used

Answers are coded exactly as in the survey file: yes/no as 1/0, sex 1 = male, general health 1 (excellent) to 5 (poor),
13 five-year age groups, 6 education levels, 8 income bands (2015 US dollars). BMI is computed from height and weight,
rounded to a whole number (as recorded in the survey file) and limited to the survey's range (12 to 98; a BMI below
10 or above 100 is rejected as implausible); it is then
log-transformed and standardized, and the two day counts are divided by 30, as in training.

## Verification

- The exported model reproduces the RQ1 final model exactly: 241 trees, test macro-F1 0.4531 and the test confusion
  matrix [[33875, 4305, 4561], [412, 237, 277], [2203, 1541, 3325]] on all 50,736 test respondents.
- 25 automated tests (`tests/test_calculator.py`): the whole test set through the app's own input coding; 300 reference
  predictions; explanations adding up to the model output; age groups, BMI formulas and input validation; and the
  Streamlit app itself (welcome page and step navigation, result matching the model, answers kept across steps
  and after "Edit my answers", reset by "Start a new assessment", the three height/weight modes, out-of-range BMI, implausible height and weight blocking "Next").

## Limits

Not a diagnosis. Labels are doctor diagnoses, so the model learns who is diagnosed as much as who is at risk. With one
decision rule for everyone, the flag is raised more often for people with lower income or less education (RQ3).
Self-reported 2015 US survey data.
