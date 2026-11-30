"""DA 591 Group 4: Diabetes and Prediabetes Risk Calculator (Streamlit).
Run: streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

import risk_model as rm

st.set_page_config(page_title="Diabetes and Prediabetes Risk Calculator", page_icon="🩺", layout="wide")
st.markdown("""
<style>
html, body, [class*="css"] { font-size: 18px; }
.block-container { padding-top: 1.6rem; max-width: 1180px; }
h1 { font-size: 2.1rem !important; }
div[data-testid="stMetricValue"] { font-size: 2.3rem; }
div[data-testid="stMetricLabel"] p { font-size: 1.05rem; }
.flag { border-radius: 10px; padding: 1rem 1.2rem; margin: 0.4rem 0 1rem 0; font-size: 1.12rem; line-height: 1.5; }
.flag-none { background: #eef6ee; border-left: 6px solid #2e7d32; }
.flag-pre  { background: #fff4e5; border-left: 6px solid #e8710a; }
.flag-dia  { background: #fdecea; border-left: 6px solid #c62828; }
.small { color: #555; font-size: 0.95rem; }
</style>""", unsafe_allow_html=True)

CFG, PERF = rm.CONFIG, rm.CONFIG["performance"]
YN = {"No": 0, "Yes": 1}

st.title("Diabetes and Prediabetes Risk Calculator")
st.markdown("Answer 21 questions taken from the CDC's 2015 Behavioral Risk Factor Surveillance System (BRFSS) survey. "
            "The calculator estimates how likely it is that someone with your answers reports **no diabetes**, "
            "**prediabetes** or **diabetes**, and explains which answers drive the estimate.")
st.warning("**This is not a diagnosis.** It is a research model built on survey answers. Only a blood test (HbA1c or "
           "fasting glucose) can show whether you have prediabetes or diabetes. If you have concerns, talk to a doctor.")


def yes_no(label, key, default="No", help=None):
    return YN[st.radio(label, ["No", "Yes"], index=["No", "Yes"].index(default), horizontal=True, key=key, help=help)]


st.subheader("Your answers")
st.caption("Your result below updates as soon as you change an answer.")
with st.container(border=True):
    c1, c2, c3 = st.columns(3, gap="large")
    with c1:
        st.subheader("About you")
        age_years = st.number_input("Age (years)", min_value=18, max_value=120, value=45, step=1, key="age")
        sex = st.radio("Sex", ["Female", "Male"], horizontal=True, key="sex")
        units = st.radio("Height and weight", ["Metric (cm, kg)", "US (ft, in, lb)", "I know my BMI"], key="units")
        if units.startswith("Metric"):
            h = st.number_input("Height (cm)", 100.0, 250.0, 170.0, 0.5, key="h_cm")
            w = st.number_input("Weight (kg)", 25.0, 350.0, 75.0, 0.5, key="w_kg")
        elif units.startswith("US"):
            a, b = st.columns(2)
            ft = a.number_input("Height (ft)", 3, 8, 5, 1, key="h_ft")
            inch = b.number_input("(in)", 0, 11, 7, 1, key="h_in")
            lb = st.number_input("Weight (lb)", 55.0, 770.0, 165.0, 1.0, key="w_lb")
        else:
            bmi_direct = st.number_input("BMI (kg/m²)", 10.0, 100.0, 26.0, 0.1, key="bmi")
        education = st.selectbox("Highest level of school completed", list(rm.EDUCATION), index=5,
                                 format_func=rm.EDUCATION.get, key="edu")
        income = st.selectbox("Annual household income", list(rm.INCOME), index=6, format_func=rm.INCOME.get, key="inc",
                              help="Income bands as asked in the 2015 survey.")
    with c2:
        st.subheader("Health history")
        st.caption("Has a doctor, nurse or other health professional ever told you that you have…")
        high_bp = yes_no("High blood pressure?", "bp")
        high_chol = yes_no("High blood cholesterol?", "chol")
        stroke = yes_no("Had a stroke?", "stroke")
        heart = yes_no("Coronary heart disease or a heart attack?", "heart")
        chol_check = yes_no("Have you had your cholesterol checked in the past 5 years?", "cholcheck", "Yes")
        diff_walk = yes_no("Do you have serious difficulty walking or climbing stairs?", "walk")
        st.subheader("General health")
        gen = st.select_slider("In general, your health is…", options=list(rm.GENHLTH), value=3,
                               format_func=rm.GENHLTH.get, key="gen")
        phys_days = st.slider("Past 30 days: days your physical health was not good", 0, 30, 0, key="phys")
        ment_days = st.slider("Past 30 days: days your mental health was not good", 0, 30, 0, key="ment")
    with c3:
        st.subheader("Lifestyle")
        smoker = yes_no("Have you smoked at least 100 cigarettes in your life?", "smoke", help="About 5 packs.")
        phys_act = yes_no("Any physical activity or exercise in the past 30 days, other than your job?", "act", "Yes")
        fruit = yes_no("Do you eat fruit at least once a day?", "fruit", "Yes")
        veg = yes_no("Do you eat vegetables at least once a day?", "veg", "Yes")
        heavy = yes_no("Heavy drinking?", "alc",
                       help="More than 14 drinks a week for men, more than 7 a week for women.")
        st.subheader("Access to care")
        coverage = yes_no("Do you have any health care coverage?", "cov", "Yes")
        no_doc = yes_no("In the past 12 months, did cost stop you from seeing a doctor when you needed to?", "nodoc")

result = None
if True:
    try:
        if units.startswith("Metric"):
            bmi = rm.bmi_metric(h, w)
        elif units.startswith("US"):
            bmi = rm.bmi_imperial(ft, inch, lb)
        else:
            bmi = bmi_direct
        answers = {"HighBP": high_bp, "HighChol": high_chol, "CholCheck": chol_check, "Smoker": smoker, "Stroke": stroke,
                   "HeartDiseaseorAttack": heart, "PhysActivity": phys_act, "Fruits": fruit, "Veggies": veg,
                   "HvyAlcoholConsump": heavy, "AnyHealthcare": coverage, "NoDocbcCost": no_doc, "DiffWalk": diff_walk,
                   "Sex": 1 if sex == "Male" else 0, "GenHlth": gen, "Age": rm.age_to_group(age_years),
                   "Education": education, "Income": income, "BMI": bmi, "MentHlth": ment_days, "PhysHlth": phys_days}
        result = (answers, rm.assess(answers))
    except ValueError as e:
        st.error(str(e))

if result is not None:
    answers, r = result
    st.divider()
    st.header("Your result")
    for n in r.notes:
        st.info(n)
    st.markdown(f"<span class='small'>Your BMI: {answers['BMI']:.1f} (used as {rm.survey_bmi(answers['BMI'])}, because the "
                f"survey records whole numbers) · age group: {rm.describe('Age', answers['Age'])}</span>",
                unsafe_allow_html=True)
    base = CFG["base_rates"]
    m1, m2, m3 = st.columns(3)
    for col, cls, b in zip((m1, m2, m3), rm.CLASSES, base):
        col.metric(f"{cls}", f"{r.probabilities[cls] * 100:.1f}%",
                   help=f"Share of all survey respondents: {b * 100:.1f}%")
        col.caption(f"Survey average: {b * 100:.1f}%" + ("" if cls == "No diabetes" else
                    f"  ·  you: {r.relative_to_average[cls]:.1f}× the average"))

    pre_pct, dia_pct = r.percentile["prediabetes"], r.percentile["diabetes"]
    if r.flag == "No diabetes":
        st.markdown("<div class='flag flag-none'><b>No flag.</b> Under the model's decision rule, your answers do not "
                    "trigger a prediabetes or diabetes flag. This does not rule either out: the model misses many "
                    f"cases (it flags {PERF['recall']['prediabetes'] * 100:.0f}% of people with diagnosed prediabetes and "
                    f"{PERF['recall']['diabetes'] * 100:.0f}% of people with diabetes).</div>", unsafe_allow_html=True)
    elif r.flag == "Prediabetes":
        st.markdown("<div class='flag flag-pre'><b>Flag: possible prediabetes.</b> Your answers resemble those of "
                    "respondents with prediabetes more than most. The flag is a prompt to consider a blood test, not a "
                    f"diagnosis: among survey respondents flagged this way, about "
                    f"{PERF['precision']['prediabetes'] * 100:.0f} in 100 reported diagnosed prediabetes (many more may "
                    "have had undiagnosed prediabetes, which the survey cannot show).</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='flag flag-dia'><b>Flag: possible diabetes.</b> Your answers resemble those of "
                    "respondents with diabetes. Among survey respondents flagged this way, about "
                    f"{PERF['precision']['diabetes'] * 100:.0f} in 100 reported diabetes. Please talk to a doctor about "
                    "testing.</div>", unsafe_allow_html=True)
    st.markdown(f"Your estimated prediabetes probability is higher than **{pre_pct:.0f}%** of survey respondents, and your "
                f"diabetes probability higher than **{dia_pct:.0f}%**.")

    st.subheader("What drives your estimate")
    st.caption("Each bar shows how much one answer moves your estimate compared with the average respondent "
               "(exact SHAP values, on the log-odds scale against no diabetes). Orange raises it; blue lowers it.")
    tabs = st.tabs(["Prediabetes", "Diabetes"])
    for tab, key in zip(tabs, ["prediabetes", "diabetes"]):
        with tab:
            top = r.contributions[key][:8]
            df = pd.DataFrame({"Answer": [f"{rm.LABEL[f]}: {a}" for f, a, _ in top], "Effect": [c for _, _, c in top]})
            df["Direction"] = ["Raises" if c > 0 else "Lowers" for c in df.Effect]
            chart = (alt.Chart(df).mark_bar(cornerRadiusEnd=3)
                     .encode(x=alt.X("Effect:Q", title="Effect on log-odds (vs no diabetes)",
                                     axis=alt.Axis(labelFontSize=13, titleFontSize=15)),
                             y=alt.Y("Answer:N", sort=list(df.Answer), title=None,
                                     axis=alt.Axis(labelLimit=460, labelFontSize=15)),
                             color=alt.Color("Direction:N", scale=alt.Scale(domain=["Raises", "Lowers"],
                                                                            range=["#e8710a", "#2a78d6"]), legend=None),
                             tooltip=["Answer", alt.Tooltip("Effect:Q", format="+.3f")])
                     .properties(height=34 * len(df) + 20))
            st.altair_chart(chart, width="stretch")

    with st.expander("About this calculator and its limits"):
        st.markdown(f"""
**Model.** XGBoost (241 trees) trained on 202,944 adults from the BRFSS 2015 survey (three-class file:
no diabetes, prediabetes, diabetes; 10% of them held back to decide when to stop training) and tested once on
50,736 others. A decision rule chosen in our
RQ1 analysis (threshold moving) decides the flag: probabilities are multiplied by 1, 27.5 and 3.2
before the largest is taken, because prediabetes is rare (1.8% of respondents).

**How well it works (test set).** Macro-F1 {PERF['macro_f1']:.3f} [{PERF['macro_f1_ci'][0]:.3f}, {PERF['macro_f1_ci'][1]:.3f}].
It flags {PERF['recall']['prediabetes'] * 100:.1f}% of respondents with prediabetes and {PERF['recall']['diabetes'] * 100:.1f}% of
those with diabetes; {PERF['false_alarm_rate'] * 100:.1f}% of people without diabetes are flagged. Ranking quality (ROC-AUC):
prediabetes {PERF['roc_auc']['prediabetes']:.2f}, diabetes {PERF['roc_auc']['diabetes']:.2f}.

**Limits.**
- *Labels are diagnoses.* "Prediabetes" means a doctor told the respondent; most people with prediabetes have never been
  told, so the model learns who is diagnosed as much as who is at risk.
- *Fairness (RQ3).* The probabilities are accurate on average for every income and education group, but with one rule
  for everyone the flag is raised far more often for people with lower income or less education, where both
  conditions are more common.
- *Survey answers only.* No blood tests, family history or waist size; answers are self-reported.
- *2015 data, US adults.* Results may not transfer to other years or countries; income bands are in 2015 US dollars.

DA 591 Data Science and Analytic Practicum · Group 4: Kiruok Fancy, Izuchukwu Mac-Anthony, Edwin Mutwo ·
The Catholic University of America.
""")
