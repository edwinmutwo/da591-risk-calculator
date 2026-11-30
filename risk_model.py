"""Model logic for the DA 591 Group 4 diabetes and prediabetes risk calculator (no Streamlit code here, so it can be tested).

The model is the final model of the RQ1 rerun: untreated XGBoost (depth 4, minimum child weight 10, column share 1.0,
241 trees) with threshold moving (probabilities multiplied by 1, 27.5238 and 3.1748 before the largest is taken).
Answers are entered in the units of the BRFSS 2015 survey and encoded exactly as in training."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xgboost as xgb

MODEL_DIR = Path(__file__).parent / "model"
CONFIG = json.loads((MODEL_DIR / "config.json").read_text())
FEATURES: list[str] = CONFIG["features"]
WEIGHTS = np.array(CONFIG["rule_weights"])
CLASSES = CONFIG["classes"]

# ---- answer options, coded as in the BRFSS 2015 codebook (the Kaggle three-class file uses the same codes) ----
AGE_GROUPS = [(1, "18 to 24", 18, 24), (2, "25 to 29", 25, 29), (3, "30 to 34", 30, 34), (4, "35 to 39", 35, 39),
              (5, "40 to 44", 40, 44), (6, "45 to 49", 45, 49), (7, "50 to 54", 50, 54), (8, "55 to 59", 55, 59),
              (9, "60 to 64", 60, 64), (10, "65 to 69", 65, 69), (11, "70 to 74", 70, 74), (12, "75 to 79", 75, 79),
              (13, "80 or older", 80, 200)]
GENHLTH = {1: "Excellent", 2: "Very good", 3: "Good", 4: "Fair", 5: "Poor"}
EDUCATION = {1: "Never attended / kindergarten", 2: "Grades 1 to 8", 3: "Grades 9 to 11",
             4: "High school graduate or GED", 5: "Some college (1 to 3 years)", 6: "College graduate (4+ years)"}
INCOME = {1: "Less than $10,000", 2: "$10,000 to less than $15,000", 3: "$15,000 to less than $20,000",
          4: "$20,000 to less than $25,000", 5: "$25,000 to less than $35,000", 6: "$35,000 to less than $50,000",
          7: "$50,000 to less than $75,000", 8: "$75,000 or more"}
SEX = {0: "Female", 1: "Male"}
YES_NO = ["HighBP", "HighChol", "CholCheck", "Smoker", "Stroke", "HeartDiseaseorAttack", "PhysActivity", "Fruits",
          "Veggies", "HvyAlcoholConsump", "AnyHealthcare", "NoDocbcCost", "DiffWalk"]
LABEL = {"HighBP": "High blood pressure", "HighChol": "High cholesterol", "CholCheck": "Cholesterol checked in last 5 years",
         "Smoker": "Smoked 100+ cigarettes in lifetime", "Stroke": "Ever had a stroke",
         "HeartDiseaseorAttack": "Heart disease or heart attack", "PhysActivity": "Physical activity in last 30 days",
         "Fruits": "Fruit at least once a day", "Veggies": "Vegetables at least once a day",
         "HvyAlcoholConsump": "Heavy drinking", "AnyHealthcare": "Has health coverage",
         "NoDocbcCost": "Skipped a doctor because of cost", "DiffWalk": "Serious difficulty walking or climbing stairs",
         "Sex": "Sex", "GenHlth": "General health", "Age": "Age group", "Education": "Education", "Income": "Household income",
         "BMI": "Body mass index (BMI)", "MentHlth": "Days of poor mental health", "PhysHlth": "Days of poor physical health"}


def age_to_group(years: float) -> int:
    """BRFSS five-year age group (1 = 18 to 24 ... 13 = 80 or older)."""
    if years is None or not math.isfinite(years) or years < 18:
        raise ValueError("The calculator is for adults aged 18 or older.")
    for code, _, lo, hi in AGE_GROUPS:
        if lo <= int(years) <= hi:
            return code
    return 13


def bmi_metric(height_cm: float, weight_kg: float) -> float:
    if not (height_cm > 0 and weight_kg > 0):
        raise ValueError("Height and weight must be positive.")
    return weight_kg / (height_cm / 100.0) ** 2


def bmi_imperial(feet: float, inches: float, pounds: float) -> float:
    total_in = feet * 12 + inches
    if not (total_in > 0 and pounds > 0):
        raise ValueError("Height and weight must be positive.")
    return 703.0 * pounds / total_in ** 2


def validate(answers: dict) -> list[str]:
    """Raise ValueError for impossible answers; return notes for answers outside the survey's range."""
    missing = [f for f in FEATURES if f not in answers]
    if missing:
        raise ValueError(f"Missing answers: {missing}")
    for f in YES_NO + ["Sex"]:
        if answers[f] not in (0, 1):
            raise ValueError(f"{f} must be 0 or 1")
    for f, valid in [("GenHlth", GENHLTH), ("Education", EDUCATION), ("Income", INCOME)]:
        if answers[f] not in valid:
            raise ValueError(f"{f} must be one of {sorted(valid)}")
    if answers["Age"] not in range(1, 14):
        raise ValueError("Age must be an age-group code from 1 to 13")
    for f in ("MentHlth", "PhysHlth"):
        if not (0 <= answers[f] <= 30):
            raise ValueError(f"{f} must be between 0 and 30 days")
    notes = []
    lo, hi = CONFIG["bmi_range"]
    if not (math.isfinite(answers["BMI"]) and 10 <= answers["BMI"] <= 100):
        raise ValueError(f"A BMI of {answers['BMI']:.1f} is not plausible. Please check the height and weight you entered.")
    if not lo <= answers["BMI"] <= hi:
        notes.append(f"BMI {answers['BMI']:.1f} is outside the survey's range ({lo:.0f} to {hi:.0f}); "
                     f"the model treats it as {survey_bmi(answers['BMI'])}.")
    return notes


def survey_bmi(bmi: float) -> int:
    """BMI as the model saw it in training: a whole number (the survey file records whole numbers), within 12 to 98."""
    lo, hi = CONFIG["bmi_range"]
    return int(min(max(math.floor(bmi + 0.5), lo), hi))


def encode(answers: dict) -> np.ndarray:
    """Answers in survey units -> the model's input row (log-BMI z-score; days divided by 30), exactly as in training."""
    row = []
    for f in FEATURES:
        v = float(answers[f])
        if f == "BMI":
            v = (math.log(survey_bmi(v)) - CONFIG["log_bmi_mean"]) / CONFIG["log_bmi_sd"]
        elif f in ("MentHlth", "PhysHlth"):
            v = v / 30.0
        row.append(v)
    return np.array([row], dtype=np.float64)


_BOOSTER: xgb.Booster | None = None


def booster() -> xgb.Booster:
    global _BOOSTER
    if _BOOSTER is None:
        b = xgb.Booster()
        b.load_model(str(MODEL_DIR / CONFIG["model_file"]))
        assert b.num_boosted_rounds() == CONFIG["trees"], "unexpected model file"
        _BOOSTER = b
    return _BOOSTER


def predict_proba(X: np.ndarray) -> np.ndarray:
    return booster().predict(xgb.DMatrix(X, feature_names=FEATURES)).astype(np.float64)


def percentile(value: float, cls: str) -> float:
    """Share of test-set respondents (in %) whose predicted probability is below this value."""
    t = CONFIG["test_percentiles"]
    return float(np.interp(value, t[cls], t["q"]))


def describe(f: str, v) -> str:
    """The person's answer in words."""
    if f in YES_NO:
        return "Yes" if v == 1 else "No"
    if f == "Sex":
        return SEX[int(v)]
    if f == "GenHlth":
        return GENHLTH[int(v)]
    if f == "Age":
        return next(lab for c, lab, _, _ in AGE_GROUPS if c == int(v))
    if f == "Education":
        return EDUCATION[int(v)]
    if f == "Income":
        return INCOME[int(v)]
    if f == "BMI":
        return f"{v:.1f}"
    return f"{int(round(v))} of 30"


@dataclass
class Result:
    probabilities: dict          # class -> probability
    flag: str                    # class chosen by the model's decision rule
    relative_to_average: dict    # class -> probability / share of that class in the survey
    percentile: dict             # "prediabetes"/"diabetes" -> % of respondents below
    contributions: dict          # "prediabetes"/"diabetes" -> list of (feature, answer, contribution in log-odds)
    notes: list


def assess(answers: dict) -> Result:
    notes = validate(answers)
    X = encode(answers)
    p = predict_proba(X)[0]
    flag = CLASSES[int(np.argmax(p * WEIGHTS))]
    C = booster().predict(xgb.DMatrix(X, feature_names=FEATURES), pred_contribs=True)[0].astype(np.float64)  # (3, 22)
    raw = booster().predict(xgb.DMatrix(X, feature_names=FEATURES), output_margin=True)[0]
    assert np.allclose(C.sum(1), raw, atol=1e-4), "explanation does not add up to the model output"
    contrib = {}
    for k, name in [(1, "prediabetes"), (2, "diabetes")]:
        d = C[k, :-1] - C[0, :-1]          # contribution to the log-odds of this class against no diabetes
        contrib[name] = sorted([(f, describe(f, answers[f]), float(d[i])) for i, f in enumerate(FEATURES)],
                               key=lambda t: -abs(t[2]))
    base = CONFIG["base_rates"]
    return Result(probabilities={c: float(p[i]) for i, c in enumerate(CLASSES)}, flag=flag,
                  relative_to_average={c: float(p[i] / base[i]) for i, c in enumerate(CLASSES)},
                  percentile={"prediabetes": percentile(p[1], "prediabetes"), "diabetes": percentile(p[2], "diabetes")},
                  contributions=contrib, notes=notes)
