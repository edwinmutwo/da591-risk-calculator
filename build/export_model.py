"""Refit the final RQ1 model exactly, verify it, and export it with everything the calculator needs.
Output: app/model/final_xgb.json (XGBoost model) and app/model/config.json."""
import json, hashlib, os, sys
from pathlib import Path
import numpy as np, pandas as pd, xgboost as xgb, sklearn
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, f1_score

DATA = os.environ.get("DA591_DATA", "diabetes_012_health_indicators_BRFSS2015.csv")
HERE = Path(__file__).resolve().parent
OUT = str((HERE.parent / "model") if (HERE.parent / "app.py").exists() else (HERE.parent / "app" / "model")) + "/"
SEED = 42
FEATURES = ["HighBP", "HighChol", "CholCheck", "Smoker", "Stroke", "HeartDiseaseorAttack", "PhysActivity", "Fruits",
            "Veggies", "HvyAlcoholConsump", "AnyHealthcare", "NoDocbcCost", "DiffWalk", "Sex", "GenHlth", "Age",
            "Education", "Income", "BMI", "MentHlth", "PhysHlth"]
assert xgb.__version__ == "3.4.1" and sklearn.__version__ == "1.9.1"
assert hashlib.sha256(open(DATA, "rb").read()).hexdigest() == "a971809d0786d2d7d7f6070f83dfe8af9d860ea33a79e0e2701c8a49f78f9861"
base = pd.read_csv(DATA)
train_raw, test_raw = train_test_split(base, test_size=0.2, stratify=base["Diabetes_012"], random_state=SEED)
assert hashlib.sha256(np.sort(test_raw.index.values).astype(np.int64).tobytes()).hexdigest()[:12] == "42de8c075411"
lb = np.log(train_raw["BMI"]); MU, SD = float(lb.mean()), float(lb.std(ddof=0))
assert (round(MU, 6), round(SD, 6)) == (3.322882, 0.209691)

def encode(d):
    d = d[FEATURES].astype(float).copy()
    d["BMI"] = (np.log(d["BMI"]) - MU) / SD; d["MentHlth"] = d["MentHlth"] / 30.0; d["PhysHlth"] = d["PhysHlth"] / 30.0
    return d.to_numpy(np.float64)

X, y = encode(train_raw.reset_index(drop=True)), train_raw["Diabetes_012"].to_numpy(int)
Xt, yt = encode(test_raw.reset_index(drop=True)), test_raw["Diabetes_012"].to_numpy(int)
fi, ei = train_test_split(np.arange(len(y)), test_size=0.1, stratify=y, random_state=SEED); fi, ei = np.sort(fi), np.sort(ei)
m = xgb.XGBClassifier(objective="multi:softprob", num_class=3, n_estimators=2000, learning_rate=0.05, subsample=0.8,
                      reg_lambda=1.0, tree_method="hist", eval_metric="mlogloss", early_stopping_rounds=50, n_jobs=-1,
                      random_state=SEED, max_depth=4, min_child_weight=10.0, colsample_bytree=1.0)
m.fit(X[fi], y[fi], eval_set=[(X[ei], y[ei])], verbose=False)
assert m.best_iteration + 1 == 241
W = np.array([1.0, 27.5238, 3.1748])
P = m.predict_proba(Xt); pred = (P * W).argmax(1)
cm = confusion_matrix(yt, pred).tolist()
assert cm == [[33875, 4305, 4561], [412, 237, 277], [2203, 1541, 3325]] and abs(f1_score(yt, pred, average="macro") - 0.45310093848223937) < 1e-12

# keep only the 241 trees used (best iteration), so the saved model needs no iteration setting
booster = m.get_booster()[: m.best_iteration + 1]
booster.feature_names = FEATURES
booster.save_model(OUT + "final_xgb.json")
b2 = xgb.Booster(); b2.load_model(OUT + "final_xgb.json")
P2 = b2.predict(xgb.DMatrix(Xt, feature_names=FEATURES))
assert np.abs(P2 - P).max() < 1e-7, np.abs(P2 - P).max()
assert (((P2 * W).argmax(1)) == pred).all()

cmn = np.array(cm)
perf = {"test_rows": int(len(yt)), "macro_f1": 0.4531, "macro_f1_ci": [0.449, 0.457],
        "recall": {"prediabetes": float(cmn[1, 1] / cmn[1].sum()), "diabetes": float(cmn[2, 2] / cmn[2].sum())},
        "precision": {"prediabetes": float(cmn[1, 1] / cmn[:, 1].sum()), "diabetes": float(cmn[2, 2] / cmn[:, 2].sum())},
        "false_alarm_rate": float((cmn[0, 1] + cmn[0, 2]) / cmn[0].sum()),
        "roc_auc": {"prediabetes": 0.7100, "diabetes": 0.8291}, "confusion_matrix": cm}
# percentile tables of test-set probabilities (to place a person among survey respondents)
qs = np.linspace(0, 100, 201)
cfg = {"model_file": "final_xgb.json", "features": FEATURES, "log_bmi_mean": MU, "log_bmi_sd": SD,
       "bmi_range": [float(base.BMI.min()), float(base.BMI.max())], "rule_weights": W.tolist(),
       "classes": ["No diabetes", "Prediabetes", "Diabetes"],
       "base_rates": (np.bincount(base["Diabetes_012"].astype(int)) / len(base)).tolist(),
       "test_percentiles": {"q": qs.tolist(), "prediabetes": np.percentile(P[:, 1], qs).tolist(),
                            "diabetes": np.percentile(P[:, 2], qs).tolist()},
       "performance": perf, "trees": int(m.best_iteration + 1),
       "versions": {"xgboost": xgb.__version__, "scikit-learn": sklearn.__version__},
       "source": "DA 591 Group 4, RQ1 rerun final model: untreated XGBoost (depth 4, min child weight 10, column share 1.0) "
                 "with threshold moving; random stratified 80/20 split, seed 42"}
json.dump(cfg, open(OUT + "config.json", "w"), indent=1)
# reference predictions for the app's self-test: 300 test respondents in raw units with their exact probabilities
ref = test_raw.reset_index(drop=True).sample(300, random_state=SEED)
ref_out = ref[FEATURES].copy(); ref_out[["p0", "p1", "p2"]] = P2[ref.index]
ref_out.to_csv(HERE / "reference_predictions.csv", index=False)
print("exported; 241 trees; test macro-F1 0.4531 and confusion matrix reproduced; saved model identical (max diff",
      f"{np.abs(P2 - P).max():.1e})")
print(json.dumps(perf, indent=1))
