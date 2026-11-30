"""Tests for the risk calculator: model reproduction, input coding, explanations, and the Streamlit app itself.
Run from the calculator folder:  python -m pytest -q tests
(set DA591_DATA to the original BRFSS file to include the whole-test-set check)"""
import math, sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT if (ROOT / "app.py").exists() else ROOT / "app"
sys.path.insert(0, str(APP))
import risk_model as rm  # noqa: E402

import os
DATA = Path(os.environ.get("DA591_DATA", "/mnt/user-data/uploads/diabetes_012_health_indicators_BRFSS2015Original_dataset.csv"))
REF = ROOT / "build" / "reference_predictions.csv"


def answers_from_row(row):
    return {f: (float(row[f]) if f == "BMI" else int(row[f])) for f in rm.FEATURES}


# ---------------------------------------------------------------- model reproduction
@pytest.mark.skipif(not DATA.exists(), reason="original data file not available")
def test_whole_test_set_reproduces_final_model():
    from sklearn.model_selection import train_test_split
    d = pd.read_csv(DATA)
    _, te = train_test_split(d, test_size=0.2, stratify=d.Diabetes_012, random_state=42)
    X = np.vstack([rm.encode(answers_from_row(r)) for _, r in te[rm.FEATURES].iterrows()])
    P = rm.predict_proba(X)
    pred = (P * rm.WEIGHTS).argmax(1)
    y = te.Diabetes_012.to_numpy(int)
    cm = np.bincount(y * 3 + pred, minlength=9).reshape(3, 3).tolist()
    assert cm == [[33875, 4305, 4561], [412, 237, 277], [2203, 1541, 3325]]
    assert cm == rm.CONFIG["performance"]["confusion_matrix"]


def test_reference_predictions_exact():
    ref = pd.read_csv(REF)
    for _, r in ref.iterrows():
        res = rm.assess(answers_from_row(r))
        p = np.array([res.probabilities[c] for c in rm.CLASSES])
        assert np.abs(p - r[["p0", "p1", "p2"]].to_numpy(float)).max() < 1e-6
        assert res.flag == rm.CLASSES[int(np.argmax(p * rm.WEIGHTS))]


def test_explanations_add_up():
    ref = pd.read_csv(REF).head(50)
    import xgboost as xgb
    for _, r in ref.iterrows():
        a = answers_from_row(r)
        res = rm.assess(a)
        X = rm.encode(a)
        C = rm.booster().predict(xgb.DMatrix(X, feature_names=rm.FEATURES), pred_contribs=True)[0]
        base = {"prediabetes": C[1, -1] - C[0, -1], "diabetes": C[2, -1] - C[0, -1]}
        p = res.probabilities
        for key, cls in [("prediabetes", "Prediabetes"), ("diabetes", "Diabetes")]:
            total = sum(c for _, _, c in res.contributions[key]) + base[key]
            assert abs(total - math.log(p[cls] / p["No diabetes"])) < 1e-4
            assert len(res.contributions[key]) == 21


# ---------------------------------------------------------------- input coding
@pytest.mark.parametrize("years,code", [(18, 1), (24, 1), (25, 2), (44, 5), (45, 6), (64, 9), (65, 10), (79, 12),
                                        (80, 13), (101, 13)])
def test_age_groups(years, code):
    assert rm.age_to_group(years) == code


def test_age_under_18_rejected():
    with pytest.raises(ValueError):
        rm.age_to_group(17)


def test_bmi_formulas():
    assert abs(rm.bmi_metric(170, 75) - 75 / 1.7 ** 2) < 1e-12
    assert abs(rm.bmi_imperial(5, 7, 165) - 703 * 165 / 67 ** 2) < 1e-12
    assert abs(rm.bmi_metric(180.34, 74.84) - rm.bmi_imperial(5, 11, 165)) < 0.05   # same person, two unit systems


def test_encoding_matches_training():
    a = {f: 0 for f in rm.FEATURES} | {"GenHlth": 3, "Age": 6, "Education": 4, "Income": 5, "BMI": 30.0,
                                       "MentHlth": 15, "PhysHlth": 6}
    x = rm.encode(a)[0]
    assert x[rm.FEATURES.index("BMI")] == pytest.approx((math.log(30) - 3.322882) / 0.209691, abs=1e-5)
    assert x[rm.FEATURES.index("MentHlth")] == 0.5 and x[rm.FEATURES.index("PhysHlth")] == 0.2
    assert x[rm.FEATURES.index("Age")] == 6 and x[rm.FEATURES.index("Income")] == 5


def test_validation():
    good = {f: 0 for f in rm.FEATURES} | {"GenHlth": 3, "Age": 6, "Education": 4, "Income": 5, "BMI": 25.0,
                                          "MentHlth": 0, "PhysHlth": 0}
    assert rm.validate(good) == []
    for bad in [{"HighBP": 2}, {"GenHlth": 6}, {"Age": 14}, {"Income": 0}, {"MentHlth": 31}, {"BMI": -1}, {"BMI": 3.4},
                {"BMI": 150}]:
        with pytest.raises(ValueError):
            rm.validate(good | bad)
    notes = rm.validate(good | {"BMI": 99.5})
    assert notes and "outside" in notes[0]
    assert np.allclose(rm.encode(good | {"BMI": 99.5}), rm.encode(good | {"BMI": 98}))   # clamped to the survey range
    assert [rm.survey_bmi(v) for v in (25.49, 25.5, 26.5, 11.0, 120.0)] == [25, 26, 27, 12, 98]


def test_risk_direction_sanity():
    low = {f: 0 for f in rm.FEATURES} | {"GenHlth": 1, "Age": 2, "Education": 6, "Income": 8, "BMI": 22.0,
                                         "MentHlth": 0, "PhysHlth": 0, "CholCheck": 1, "PhysActivity": 1, "Fruits": 1,
                                         "Veggies": 1, "AnyHealthcare": 1}
    high = low | {"HighBP": 1, "HighChol": 1, "GenHlth": 4, "Age": 10, "BMI": 38.0, "DiffWalk": 1, "Income": 2}
    rl, rh = rm.assess(low), rm.assess(high)
    assert rh.probabilities["Diabetes"] > 5 * rl.probabilities["Diabetes"]
    assert rh.probabilities["Prediabetes"] > rl.probabilities["Prediabetes"]
    assert rl.flag == "No diabetes" and rh.flag != "No diabetes"


def test_percentiles_monotone():
    vals = [rm.percentile(v, "diabetes") for v in (0.001, 0.05, 0.2, 0.5, 0.9)]
    assert all(a <= b for a, b in zip(vals, vals[1:])) and 0 <= vals[0] and vals[-1] <= 100


# ---------------------------------------------------------------- the Streamlit app
def _app():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def test_app_runs_with_defaults():
    at = _app()
    assert len(at.metric) == 3
    vals = [float(m.value.rstrip("%")) for m in at.metric]
    assert abs(sum(vals) - 100) < 0.2
    assert any("No flag" in m.value or "Flag" in m.value for m in at.markdown)


def test_app_high_risk_answers_change_result():
    at = _app()
    before = [m.value for m in at.metric]
    at.radio(key="bp").set_value("Yes"); at.radio(key="chol").set_value("Yes")
    at.select_slider(key="gen").set_value(5); at.number_input(key="age").set_value(70)
    at.number_input(key="w_kg").set_value(115.0); at.radio(key="walk").set_value("Yes")
    at.run()
    assert not at.exception
    after = [m.value for m in at.metric]
    assert float(after[2].rstrip("%")) > float(before[2].rstrip("%"))
    assert any("Flag: possible" in m.value for m in at.markdown)


def test_app_unit_modes_agree():
    at = _app()
    at.radio(key="units").set_value("I know my BMI"); at.run()
    at.number_input(key="bmi").set_value(round(75 / 1.7 ** 2, 1)); at.run()
    v_bmi = [m.value for m in at.metric]
    at.radio(key="units").set_value("Metric (cm, kg)"); at.run()
    v_metric = [m.value for m in at.metric]
    assert v_bmi == v_metric                      # 170 cm and 75 kg give BMI 25.95; both are used as 26
    at.radio(key="units").set_value("US (ft, in, lb)"); at.run()
    assert not at.exception and len(at.metric) == 3


def test_app_out_of_range_bmi_note():
    at = _app()
    at.radio(key="units").set_value("I know my BMI"); at.run()
    at.number_input(key="bmi").set_value(99.5); at.run()
    assert not at.exception
    assert any("outside the survey's range" in i.value for i in at.info)


def test_app_implausible_height_weight_rejected():
    at = _app()
    at.radio(key="units").set_value("US (ft, in, lb)"); at.run()
    at.number_input(key="h_ft").set_value(8); at.number_input(key="h_in").set_value(11)
    at.number_input(key="w_lb").set_value(55.0); at.run()
    assert not at.exception and len(at.metric) == 0
    assert any("not plausible" in e.value for e in at.error)
