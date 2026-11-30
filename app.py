"""DA 591 Group 4: Diabetes and Prediabetes Risk Calculator (Streamlit).
Run: streamlit run app.py"""
import html

import altair as alt
import pandas as pd
import streamlit as st

import risk_model as rm

st.set_page_config(page_title="Diabetes and Prediabetes Risk Calculator", page_icon="🩺", layout="wide")

MAROON, MAROON_DARK = "#8A0F2E", "#5C0A1F"
st.markdown(f"""
<style>
html, body, [class*="css"] {{ font-size: 18px; }}
.block-container {{ padding-top: 1.4rem; max-width: 1120px; }}
.hero {{ background: linear-gradient(135deg, {MAROON} 0%, {MAROON_DARK} 100%); color: #fff; border-radius: 18px;
        padding: 2.1rem 2.3rem 1.8rem 2.3rem; margin-bottom: 1.2rem; box-shadow: 0 8px 24px rgba(92,10,31,0.18); }}
.hero h1 {{ color: #fff !important; font-size: 2.3rem !important; margin: 0 0 0.5rem 0; padding: 0; line-height: 1.2; }}
.hero p {{ color: #f6e9ec; font-size: 1.12rem; margin: 0 0 1rem 0; line-height: 1.55; }}
.chip {{ display: inline-block; background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.28);
        border-radius: 999px; padding: 0.28rem 0.85rem; margin: 0 0.45rem 0.45rem 0; font-size: 0.92rem; color: #fff; }}
.note {{ background: #fff8e6; border: 1px solid #f3dfa9; border-radius: 12px; padding: 0.85rem 1.1rem;
        color: #6b4e00; font-size: 1rem; line-height: 1.5; margin-bottom: 1.4rem; }}
.sec {{ font-size: 1.28rem; font-weight: 700; color: #2b2b2b; margin: 0.1rem 0 0.7rem 0; }}
.sec .num {{ display: inline-flex; align-items: center; justify-content: center; width: 1.75rem; height: 1.75rem;
            border-radius: 50%; background: {MAROON}; color: #fff; font-size: 0.95rem; margin-right: 0.55rem; }}
.hint {{ color: #6a6a6a; font-size: 0.95rem; margin: -0.3rem 0 0.6rem 0; }}
[class*="st-key-panel"] {{ border-radius: 16px !important; background: #fff !important;
        box-shadow: 0 2px 12px rgba(0,0,0,0.05); padding: 1.2rem 1.3rem !important; }}
div.stButton > button[kind="primary"] {{ padding: 0.85rem 1rem; border-radius: 12px; border: none;
        background: linear-gradient(135deg, {MAROON} 0%, {MAROON_DARK} 100%); box-shadow: 0 6px 16px rgba(92,10,31,0.25); }}
div.stButton > button[kind="primary"] p, div.stButton > button[kind="primary"] span {{ font-size: 1.25rem !important;
        font-weight: 700 !important; }}
.cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin: 0.4rem 0 1.1rem 0; }}
@media (max-width: 760px) {{ .cards {{ grid-template-columns: 1fr; }} .hero {{ padding: 1.5rem 1.3rem; }} }}
.card {{ background: #fff; border-radius: 16px; padding: 1.1rem 1.2rem 1rem 1.2rem; border: 1px solid #ececec;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05); border-top: 6px solid var(--c); }}
.card .lab {{ font-size: 1.02rem; font-weight: 600; color: #444; }}
.card .val {{ font-size: 2.6rem; font-weight: 800; color: var(--c); line-height: 1.15; margin: 0.15rem 0 0.4rem 0; }}
.bar {{ position: relative; height: 10px; background: #f0f0f0; border-radius: 999px; overflow: hidden; }}
.bar .fill {{ position: absolute; left: 0; top: 0; bottom: 0; background: var(--c); border-radius: 999px; }}
.card .avg {{ font-size: 0.93rem; color: #666; margin-top: 0.55rem; }}
.flag {{ border-radius: 14px; padding: 1.05rem 1.25rem; margin: 0.2rem 0 1rem 0; font-size: 1.1rem; line-height: 1.55; }}
.flag-none {{ background: #edf7ee; border-left: 7px solid #2e7d32; }}
.flag-pre  {{ background: #fff3e3; border-left: 7px solid #e8710a; }}
.flag-dia  {{ background: #fdecea; border-left: 7px solid #c62828; }}
.foot {{ color: #777; font-size: 0.9rem; text-align: center; margin-top: 2rem; }}
</style>""", unsafe_allow_html=True)

CFG, PERF = rm.CONFIG, rm.CONFIG["performance"]
YN = {"No": 0, "Yes": 1}
COLOR = {"No diabetes": "#2e7d32", "Prediabetes": "#e8710a", "Diabetes": "#c62828"}

st.markdown("""
<div class="hero">
  <h1>Diabetes and Prediabetes Risk Calculator</h1>
  <p>Answer 21 questions from the CDC's 2015 Behavioral Risk Factor Surveillance System (BRFSS) survey. The calculator
  estimates how likely someone with your answers is to report no diabetes, prediabetes or diabetes, and shows which
  answers drive the estimate.</p>
  <span class="chip">21 questions</span><span class="chip">About 2 minutes</span>
  <span class="chip">Built on 253,680 survey responses</span><span class="chip">Your answers are not saved</span>
</div>
<div class="note"><b>This is not a diagnosis.</b> It is a research model built on survey answers. Only a blood test
(HbA1c or fasting glucose) can show whether you have prediabetes or diabetes. If you have concerns, talk to a doctor.</div>
""", unsafe_allow_html=True)


def section(num, title, hint=None):
    st.markdown(f"<div class='sec'><span class='num'>{num}</span>{title}</div>"
                + (f"<div class='hint'>{hint}</div>" if hint else ""), unsafe_allow_html=True)


def yes_no(label, key, default="No", help=None):
    return YN[st.radio(label, ["No", "Yes"], index=["No", "Yes"].index(default), horizontal=True, key=key, help=help)]


row1 = st.columns(2, gap="medium")
with row1[0].container(border=True, key="panel_about"):
    section(1, "About you")
    age_years = st.number_input("Age (years)", min_value=18, max_value=120, value=45, step=1, key="age")
    sex = st.radio("Sex", ["Female", "Male"], horizontal=True, key="sex")
    units = st.radio("Height and weight", ["Metric (cm, kg)", "US (ft, in, lb)", "I know my BMI"], horizontal=True,
                     key="units")
    if units.startswith("Metric"):
        a, b = st.columns(2)
        h = a.number_input("Height (cm)", 100.0, 250.0, 170.0, 0.5, key="h_cm")
        w = b.number_input("Weight (kg)", 25.0, 350.0, 75.0, 0.5, key="w_kg")
    elif units.startswith("US"):
        a, b, c = st.columns(3)
        ft = a.number_input("Height (ft)", 3, 8, 5, 1, key="h_ft")
        inch = b.number_input("(in)", 0, 11, 7, 1, key="h_in")
        lb = c.number_input("Weight (lb)", 55.0, 770.0, 165.0, 1.0, key="w_lb")
    else:
        bmi_direct = st.number_input("BMI (kg/m²)", 10.0, 100.0, 26.0, 0.1, key="bmi")
    education = st.selectbox("Highest level of school completed", list(rm.EDUCATION), index=5,
                             format_func=rm.EDUCATION.get, key="edu")
    income = st.selectbox("Annual household income", list(rm.INCOME), index=6, format_func=rm.INCOME.get, key="inc",
                          help="Income bands as asked in the 2015 survey.")
with row1[1].container(border=True, key="panel_history"):
    section(2, "Health history", "Has a doctor, nurse or other health professional ever told you that you have…")
    high_bp = yes_no("High blood pressure?", "bp")
    high_chol = yes_no("High blood cholesterol?", "chol")
    stroke = yes_no("Had a stroke?", "stroke")
    heart = yes_no("Coronary heart disease or a heart attack?", "heart")
    chol_check = yes_no("Have you had your cholesterol checked in the past 5 years?", "cholcheck", "Yes")
    diff_walk = yes_no("Do you have serious difficulty walking or climbing stairs?", "walk")

row2 = st.columns(2, gap="medium")
with row2[0].container(border=True, key="panel_general"):
    section(3, "General health")
    gen = st.select_slider("In general, your health is…", options=list(rm.GENHLTH), value=3,
                           format_func=rm.GENHLTH.get, key="gen")
    phys_days = st.slider("Past 30 days: days your physical health was not good", 0, 30, 0, key="phys")
    ment_days = st.slider("Past 30 days: days your mental health was not good", 0, 30, 0, key="ment")
    st.markdown("<div class='sec' style='margin-top:1.2rem'><span class='num'>5</span>Access to care</div>",
                unsafe_allow_html=True)
    coverage = yes_no("Do you have any health care coverage?", "cov", "Yes")
    no_doc = yes_no("In the past 12 months, did cost stop you from seeing a doctor when you needed to?", "nodoc")
with row2[1].container(border=True, key="panel_lifestyle"):
    section(4, "Lifestyle")
    smoker = yes_no("Have you smoked at least 100 cigarettes in your life?", "smoke", help="About 5 packs.")
    phys_act = yes_no("Any physical activity or exercise in the past 30 days, other than your job?", "act", "Yes")
    fruit = yes_no("Do you eat fruit at least once a day?", "fruit", "Yes")
    veg = yes_no("Do you eat vegetables at least once a day?", "veg", "Yes")
    heavy = yes_no("Heavy drinking?", "alc", help="More than 14 drinks a week for men, more than 7 a week for women.")

st.write("")
go = st.button("Estimate my risk", type="primary", key="go", width="stretch", icon=":material/monitor_heart:")

# collect the answers in survey units
answers, error = None, None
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
    rm.validate(answers)
except ValueError as e:
    answers, error = None, str(e)

if go:
    st.session_state["estimated_for"] = answers if error is None else None
if error:
    st.error(error)

done = st.session_state.get("estimated_for")
if done is not None and answers is not None and done != answers:
    st.info("You have changed some answers since your last estimate. Select **Estimate my risk** again to update it.")
elif done is not None and answers is not None:
    r = rm.assess(answers)
    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
    st.header("Your result")
    for n in r.notes:
        st.info(n)
    base = CFG["base_rates"]
    cards = []
    for cls, b in zip(rm.CLASSES, base):
        p = r.probabilities[cls]
        rel = "" if cls == "No diabetes" else f" · you: <b>{r.relative_to_average[cls]:.1f}×</b> the average"
        cards.append(f"<div class='card' style='--c:{COLOR[cls]}'><div class='lab'>{cls}</div>"
                     f"<div class='val'>{p * 100:.1f}%</div><div class='bar'><div class='fill' "
                     f"style='width:{max(p * 100, 0.6):.1f}%'></div></div>"
                     f"<div class='avg'>Survey average: {b * 100:.1f}%{rel}</div></div>")
    st.markdown("<div class='cards'>" + "".join(cards) + "</div>", unsafe_allow_html=True)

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
    st.markdown(f"Your estimated prediabetes probability is higher than **{r.percentile['prediabetes']:.0f}%** of survey "
                f"respondents, and your diabetes probability higher than **{r.percentile['diabetes']:.0f}%**.  \n"
                f"<span style='color:#666;font-size:0.95rem'>Your BMI: {answers['BMI']:.1f} (used as "
                f"{rm.survey_bmi(answers['BMI'])}, because the survey records whole numbers) · age group: "
                f"{html.escape(rm.describe('Age', answers['Age']))}</span>", unsafe_allow_html=True)

    with st.container(border=True, key="panel_explain"):
        st.subheader("What drives your estimate")
        st.caption("Each bar shows how much one answer moves your estimate compared with the average respondent "
                   "(exact SHAP values, on the log-odds scale against no diabetes). Orange raises it; blue lowers it.")
        tabs = st.tabs(["Prediabetes", "Diabetes"])
        for tab, key in zip(tabs, ["prediabetes", "diabetes"]):
            with tab:
                top = r.contributions[key][:8]
                df = pd.DataFrame({"Answer": [f"{rm.LABEL[f]}: {a}" for f, a, _ in top],
                                   "Effect": [c for _, _, c in top]})
                df["Direction"] = ["Raises" if c > 0 else "Lowers" for c in df.Effect]
                chart = (alt.Chart(df).mark_bar(cornerRadiusEnd=4)
                         .encode(x=alt.X("Effect:Q", title="Effect on log-odds (vs no diabetes)",
                                         axis=alt.Axis(labelFontSize=13, titleFontSize=15)),
                                 y=alt.Y("Answer:N", sort=list(df.Answer), title=None,
                                         axis=alt.Axis(labelLimit=460, labelFontSize=15)),
                                 color=alt.Color("Direction:N", scale=alt.Scale(domain=["Raises", "Lowers"],
                                                                                range=["#e8710a", "#2a78d6"]),
                                                 legend=None),
                                 tooltip=["Answer", "Direction", alt.Tooltip("Effect:Q", format="+.3f")])
                         .properties(height=36 * len(df) + 20))
                st.altair_chart(chart, width="stretch")

    with st.expander("About this calculator and its limits"):
        st.markdown(f"""
**Model.** XGBoost (241 trees) trained on 202,944 adults from the BRFSS 2015 survey (three-class file:
no diabetes, prediabetes, diabetes; 10% of them held back to decide when to stop training) and tested once on
50,736 others. A decision rule chosen in our RQ1 analysis (threshold moving) decides the flag: probabilities are
multiplied by 1, 27.5 and 3.2 before the largest is taken, because prediabetes is rare (1.8% of respondents).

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
""")
elif error is None:
    st.markdown("<div class='hint' style='text-align:center;margin-top:0.8rem'>Answer the questions above, then select "
                "<b>Estimate my risk</b> to see your result.</div>", unsafe_allow_html=True)

st.markdown("<div class='foot'>DA 591 Data Science and Analytic Practicum · Group 4: Kiruok Fancy, Izuchukwu "
            "Mac-Anthony, Edwin Mutwo · The Catholic University of America</div>", unsafe_allow_html=True)
