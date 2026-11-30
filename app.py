"""DA 591 Group 4: Diabetes and Prediabetes Risk Calculator (Streamlit).
Three screens: a welcome page, a five-step questionnaire, and the result.
Run: streamlit run app.py"""
import base64
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import risk_model as rm

st.set_page_config(page_title="Diabetes and Prediabetes Risk Calculator", page_icon="🩺", layout="wide")

RED, RED_DARK, INK = "#B3282D", "#6E1519", "#1d1d1f"
COLOR = {"No diabetes": "#2e7d32", "Prediabetes": "#e8710a", "Diabetes": "#c62828"}
CFG, PERF = rm.CONFIG, rm.CONFIG["performance"]
LOGO = base64.b64encode((Path(__file__).parent / "assets" / "cua_logo.png").read_bytes()).decode()

# ------------------------------------------------------------------ style
st.markdown(f"""
<style>
html, body, [class*="css"] {{ font-size: 18px; }}
.block-container {{ padding-top: 1rem; padding-bottom: 2rem; max-width: 1080px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.topbar {{ display: flex; align-items: center; justify-content: space-between; background: #fff; border-radius: 16px;
          padding: 0.7rem 1.3rem; box-shadow: 0 2px 12px rgba(0,0,0,0.05); margin-bottom: 1.1rem; }}
.topbar img {{ height: 76px; }}
.topbar .course {{ text-align: right; color: #555; font-size: 0.92rem; line-height: 1.35; }}
.topbar .course b {{ color: {INK}; }}
.hero {{ position: relative; overflow: hidden; border-radius: 22px; color: #fff; padding: 2.6rem 2.6rem 2.3rem 2.6rem;
        background: radial-gradient(circle at 85% 15%, rgba(255,255,255,0.14) 0, rgba(255,255,255,0) 40%),
                    linear-gradient(135deg, {RED} 0%, {RED_DARK} 100%);
        box-shadow: 0 14px 34px rgba(110,21,25,0.25); }}
.hero-grid {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 2rem; align-items: center; }}
.eyebrow {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 0.8rem; font-weight: 700; color: #ffd9db; }}
.hero h1 {{ color: #fff !important; font-size: 2.55rem !important; line-height: 1.12; margin: 0.4rem 0 0.8rem 0; padding: 0; }}
.hero p {{ color: #fbe9ea; font-size: 1.12rem; line-height: 1.6; margin: 0; }}
.preview {{ background: rgba(255,255,255,0.97); border-radius: 18px; padding: 1.1rem 1.2rem; color: {INK};
           box-shadow: 0 12px 30px rgba(0,0,0,0.22); transform: rotate(1.5deg); }}
.preview .tag {{ font-size: 0.72rem; font-weight: 700; color: #999; letter-spacing: 0.1em; text-transform: uppercase; }}
.pv-row {{ margin: 0.55rem 0; }}
.pv-row .l {{ display: flex; justify-content: space-between; font-size: 0.92rem; font-weight: 600; }}
.track {{ height: 9px; background: #eee; border-radius: 999px; overflow: hidden; margin-top: 0.25rem; }}
.track > div {{ height: 100%; border-radius: 999px; }}
.stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.9rem; margin: 1.3rem 0; }}
.stat {{ background: #fff; border-radius: 16px; padding: 1rem 1.1rem; box-shadow: 0 2px 12px rgba(0,0,0,0.05); }}
.stat .n {{ font-size: 1.75rem; font-weight: 800; color: {RED}; line-height: 1.1; }}
.stat .t {{ font-size: 0.92rem; color: #555; margin-top: 0.2rem; }}
.h2 {{ font-size: 1.55rem; font-weight: 800; color: {INK}; margin: 1.6rem 0 0.8rem 0; }}
.how {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }}
.howc {{ background: #fff; border-radius: 18px; padding: 1.3rem 1.3rem 1.2rem 1.3rem; box-shadow: 0 2px 12px rgba(0,0,0,0.05);
        border-top: 5px solid {RED}; }}
.howc .ic {{ width: 46px; height: 46px; border-radius: 12px; background: #fbeaea; display: flex; align-items: center;
            justify-content: center; margin-bottom: 0.7rem; }}
.howc h4 {{ margin: 0 0 0.35rem 0; font-size: 1.12rem; color: {INK}; }}
.howc p {{ margin: 0; color: #555; font-size: 0.98rem; line-height: 1.5; }}
.note {{ background: #fff8e6; border: 1px solid #f3dfa9; border-radius: 14px; padding: 0.95rem 1.2rem; color: #6b4e00;
        font-size: 1rem; line-height: 1.55; margin: 1.3rem 0; }}
.stepper {{ display: flex; align-items: flex-start; justify-content: space-between; margin: 0.3rem 0 0.6rem 0; }}
.st-i {{ flex: 1; text-align: center; position: relative; }}
.st-i:not(:last-child)::after {{ content: ""; position: absolute; top: 19px; left: calc(50% + 22px); right: calc(-50% + 22px);
        height: 3px; background: #e5dede; border-radius: 3px; }}
.st-i.done:not(:last-child)::after {{ background: {RED}; }}
.dot {{ width: 40px; height: 40px; border-radius: 50%; margin: 0 auto; display: flex; align-items: center; justify-content: center;
       font-weight: 800; font-size: 1rem; background: #fff; color: #999; border: 3px solid #e5dede; }}
.st-i.done .dot {{ background: {RED}; color: #fff; border-color: {RED}; }}
.st-i.now .dot {{ background: #fff; color: {RED}; border-color: {RED}; box-shadow: 0 0 0 5px rgba(179,40,45,0.15); }}
.st-i .lb {{ font-size: 0.85rem; color: #888; margin-top: 0.4rem; }}
.st-i.now .lb {{ color: {INK}; font-weight: 700; }}
.qhead {{ display: flex; align-items: center; gap: 0.9rem; margin-bottom: 0.4rem; }}
.qhead .ic {{ width: 52px; height: 52px; border-radius: 14px; background: #fbeaea; display: flex; align-items: center; justify-content: center; }}
.qhead h3 {{ margin: 0 !important; padding: 0 !important; font-size: 1.5rem !important; color: {INK}; }}
.qhead .sub {{ color: #666; font-size: 0.98rem; }}
[class*="st-key-panel"] {{ border-radius: 20px !important; background: #fff !important; box-shadow: 0 4px 18px rgba(0,0,0,0.06);
        padding: 1.4rem 1.6rem !important; }}
div.stButton > button {{ border-radius: 12px; padding: 0.7rem 1rem; }}
div.stButton > button p {{ font-size: 1.08rem; font-weight: 600; }}
div.stButton > button[kind="primary"] {{ border: none; background: linear-gradient(135deg, {RED} 0%, {RED_DARK} 100%);
        box-shadow: 0 6px 16px rgba(110,21,25,0.25); }}
div.stButton > button[kind="primary"] p {{ font-size: 1.2rem !important; font-weight: 700 !important; }}
.verdict {{ border-radius: 20px; padding: 1.4rem 1.6rem; color: #fff; margin-bottom: 1.1rem; box-shadow: 0 10px 26px rgba(0,0,0,0.12); }}
.verdict .k {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 0.8rem; font-weight: 700; opacity: 0.85; }}
.verdict .h {{ font-size: 1.85rem; font-weight: 800; margin: 0.2rem 0 0.4rem 0; line-height: 1.2; }}
.verdict .b {{ font-size: 1.05rem; line-height: 1.55; opacity: 0.96; }}
.v-none {{ background: linear-gradient(135deg, #2e7d32, #1b5e20); }}
.v-pre  {{ background: linear-gradient(135deg, #ef7d1a, #c25700); }}
.v-dia  {{ background: linear-gradient(135deg, #d32f2f, #8e1b1b); }}
.cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin: 0.2rem 0 1.1rem 0; }}
.card {{ background: #fff; border-radius: 18px; padding: 1.1rem 1.25rem; box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        border-top: 6px solid var(--c); }}
.card .lab {{ font-size: 1.02rem; font-weight: 700; color: #444; }}
.card .val {{ font-size: 2.6rem; font-weight: 800; color: var(--c); line-height: 1.15; margin: 0.15rem 0 0.45rem 0; }}
.card .avg {{ font-size: 0.92rem; color: #666; margin-top: 0.55rem; }}
.where {{ background: #fff; border-radius: 18px; padding: 1.2rem 1.4rem; box-shadow: 0 2px 12px rgba(0,0,0,0.06); margin-bottom: 1.1rem; }}
.where h4 {{ margin: 0 0 0.9rem 0; font-size: 1.2rem; color: {INK}; }}
.scale {{ position: relative; height: 12px; border-radius: 999px; margin: 0.4rem 0 0.3rem 0;
         background: linear-gradient(90deg, #d7eadb 0%, #fbe3c7 60%, #f6c7c4 100%); }}
.marker {{ position: absolute; top: -7px; width: 26px; height: 26px; border-radius: 50%; background: #fff;
          border: 5px solid var(--c); transform: translateX(-50%); box-shadow: 0 2px 6px rgba(0,0,0,0.2); }}
.scale-l {{ display: flex; justify-content: space-between; color: #888; font-size: 0.82rem; }}
.where .row {{ margin-bottom: 1.1rem; }}
.where .row .t {{ font-size: 1rem; color: #333; }}
.foot {{ color: #777; font-size: 0.88rem; text-align: center; margin-top: 2.2rem; line-height: 1.6; }}
@media (max-width: 800px) {{
  .hero-grid, .how, .cards {{ grid-template-columns: 1fr; }} .stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .hero {{ padding: 1.7rem 1.4rem; }} .hero h1 {{ font-size: 2rem !important; }} .preview {{ transform: none; }}
  .topbar .course {{ display: none; }} .st-i .lb {{ display: none; }}
}}
</style>""", unsafe_allow_html=True)

ICON = {  # simple line icons (inline SVG)
    "person": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg>',
    "heart": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"><path d="M12 21s-7-4.5-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.5-9.5 9-9.5 9z"/></svg>',
    "pulse": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l2-6 4 12 2-6h6"/></svg>',
    "leaf": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M5 19c8 0 14-6 14-14-8 0-14 6-14 14z"/><path d="M5 19 14 10"/></svg>',
    "shield": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/></svg>',
    "list": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/></svg>',
    "chart": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>',
    "bulb": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/></svg>',
}
ic = lambda name: ICON[name].format(c=RED)

# ------------------------------------------------------------------ state
DEFAULTS = {"age": 45, "sex": "Female", "units": "Metric (cm, kg)", "h_cm": 170.0, "w_kg": 75.0, "h_ft": 5, "h_in": 7,
            "w_lb": 165.0, "bmi": 26.0, "edu": 6, "inc": 7, "bp": "No", "chol": "No", "stroke": "No", "heart": "No",
            "cholcheck": "Yes", "walk": "No", "gen": 3, "phys": 0, "ment": 0, "smoke": "No", "act": "Yes",
            "fruit": "Yes", "veg": "Yes", "alc": "No", "cov": "Yes", "nodoc": "No"}
ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("step", 1)
for k, v in DEFAULTS.items():
    if k not in ss:
        ss[k] = v
    else:
        ss[k] = ss[k]          # keeps answers on steps whose questions are not on screen


def go(page, step=None, reset=False):
    if reset:
        for k, v in DEFAULTS.items():
            ss[k] = v
    ss.page = page
    if step is not None:
        ss.step = step
    ss.scroll_top = True
    ss.nav = ss.get("nav", 0) + 1          # makes each scroll script unique, so the browser runs it again


STEPS = [("About you", "person", "A few facts about you and your household."),
         ("Health history", "heart", "Has a doctor, nurse or other health professional ever told you that you have…"),
         ("General health", "pulse", "How your health has been recently."),
         ("Lifestyle", "leaf", "Smoking, activity, diet and alcohol."),
         ("Access to care", "shield", "Health coverage and cost barriers.")]


def current_bmi():
    if ss.units.startswith("Metric"):
        return rm.bmi_metric(ss.h_cm, ss.w_kg)
    if ss.units.startswith("US"):
        return rm.bmi_imperial(ss.h_ft, ss.h_in, ss.w_lb)
    return float(ss.bmi)


def answers_from_state():
    yn = lambda k: 1 if ss[k] == "Yes" else 0
    return {"HighBP": yn("bp"), "HighChol": yn("chol"), "CholCheck": yn("cholcheck"), "Smoker": yn("smoke"),
            "Stroke": yn("stroke"), "HeartDiseaseorAttack": yn("heart"), "PhysActivity": yn("act"), "Fruits": yn("fruit"),
            "Veggies": yn("veg"), "HvyAlcoholConsump": yn("alc"), "AnyHealthcare": yn("cov"), "NoDocbcCost": yn("nodoc"),
            "DiffWalk": yn("walk"), "Sex": 1 if ss.sex == "Male" else 0, "GenHlth": int(ss.gen),
            "Age": rm.age_to_group(ss.age), "Education": int(ss.edu), "Income": int(ss.inc), "BMI": current_bmi(),
            "MentHlth": int(ss.ment), "PhysHlth": int(ss.phys)}


def topbar():
    st.markdown(f"""<div class="topbar"><img src="data:image/png;base64,{LOGO}" alt="The Catholic University of America">
    <div class="course"><b>Diabetes and Prediabetes Risk Calculator</b><br>DA 591 Data Science and Analytic Practicum ·
    Group 4</div></div>""", unsafe_allow_html=True)


def footer():
    st.markdown("<div class='foot'>Kiruok Fancy · Izuchukwu Mac-Anthony · Edwin Mutwo<br>DA 591 Data Science and Analytic "
                "Practicum · Instructor: Dr. Lin-Ching Chang · The Catholic University of America</div>",
                unsafe_allow_html=True)


def about_text():
    return f"""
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
"""


if ss.pop("scroll_top", False):
    components.html("<script>const up = () => { try { const d = window.parent.document;"
                    "for (const s of ['[data-testid=\"stMain\"]', '[data-testid=\"stAppViewContainer\"]', 'section.main'])"
                    "{ const e = d.querySelector(s); if (e) e.scrollTop = 0; } window.parent.scrollTo(0, 0); } catch (e) {} };"
                    "up(); [60, 200, 450, 900].forEach(t => setTimeout(up, t));</script>"
                    f"<!-- navigation {ss.get('nav', 0)} -->", height=0)

topbar()

# ================================================================== page 1: welcome
if ss.page == "home":
    st.markdown(f"""
<div class="hero"><div class="hero-grid">
  <div><div class="eyebrow">Research tool · CDC BRFSS 2015 survey</div>
    <h1>How likely is diabetes or prediabetes for someone like you?</h1>
    <p>Answer 21 short questions about your health, habits and circumstances. A machine-learning model trained on
    a quarter of a million US survey responses estimates your chances of no diabetes, prediabetes or diabetes, and
    shows which answers matter most.</p></div>
  <div class="preview"><div class="tag">Example of a result</div>
    <div class="pv-row"><div class="l"><span>No diabetes</span><span style="color:{COLOR['No diabetes']}">72%</span></div>
      <div class="track"><div style="width:72%;background:{COLOR['No diabetes']}"></div></div></div>
    <div class="pv-row"><div class="l"><span>Prediabetes</span><span style="color:{COLOR['Prediabetes']}">3%</span></div>
      <div class="track"><div style="width:3%;background:{COLOR['Prediabetes']}"></div></div></div>
    <div class="pv-row"><div class="l"><span>Diabetes</span><span style="color:{COLOR['Diabetes']}">25%</span></div>
      <div class="track"><div style="width:25%;background:{COLOR['Diabetes']}"></div></div></div>
    <div style="font-size:0.85rem;color:#777;margin-top:0.6rem">Plus the answers that drive your estimate.</div></div>
</div></div>""", unsafe_allow_html=True)
    st.write("")
    c = st.columns([1, 1.4, 1])
    c[1].button("Start the assessment  →", type="primary", key="start", width="stretch", on_click=go, args=("questions", 1))
    st.markdown("""<div class="stats">
  <div class="stat"><div class="n">253,680</div><div class="t">survey responses behind the model</div></div>
  <div class="stat"><div class="n">21</div><div class="t">questions, about 2 minutes</div></div>
  <div class="stat"><div class="n">3</div><div class="t">outcomes: no diabetes, prediabetes, diabetes</div></div>
  <div class="stat"><div class="n">241</div><div class="t">decision trees in the model (XGBoost)</div></div>
</div>""", unsafe_allow_html=True)
    st.markdown(f"""<div class="h2">How it works</div><div class="how">
  <div class="howc"><div class="ic">{ic('list')}</div><h4>1. Answer 21 questions</h4>
    <p>Five short steps: about you, health history, general health, lifestyle and access to care.</p></div>
  <div class="howc"><div class="ic">{ic('chart')}</div><h4>2. See your estimate</h4>
    <p>Your chances of each outcome, compared with the survey average, and whether the model flags you.</p></div>
  <div class="howc"><div class="ic">{ic('bulb')}</div><h4>3. Understand why</h4>
    <p>A chart of the answers that raise or lower your estimate the most, computed exactly for you.</p></div>
</div>
<div class="note"><b>This is not a diagnosis.</b> It is a research model built on self-reported survey answers. Only a blood
test (HbA1c or fasting glucose) can show whether you have prediabetes or diabetes. If you have concerns, talk to a
doctor.</div>""", unsafe_allow_html=True)
    with st.expander("About the model and its limits"):
        st.markdown(about_text())
    footer()

# ================================================================== page 2: questions
elif ss.page == "questions":
    step = ss.step
    dots = "".join(f"<div class='st-i {'done' if i < step else 'now' if i == step else ''}'>"
                   f"<div class='dot'>{'✓' if i < step else i}</div><div class='lb'>{t}</div></div>"
                   for i, (t, _, _) in enumerate(STEPS, start=1))
    st.markdown(f"<div class='stepper'>{dots}</div>", unsafe_allow_html=True)
    title, icon, sub = STEPS[step - 1]
    error = None
    with st.container(border=True, key="panel_q"):
        st.markdown(f"<div class='qhead'><div class='ic'>{ic(icon)}</div><div><h3>{title}</h3>"
                    f"<div class='sub'>Step {step} of {len(STEPS)} · {sub}</div></div></div>", unsafe_allow_html=True)
        st.write("")
        if step == 1:
            a, b = st.columns(2, gap="large")
            a.number_input("Age (years)", min_value=18, max_value=120, step=1, key="age")
            b.radio("Sex", ["Female", "Male"], horizontal=True, key="sex")
            st.radio("Height and weight", ["Metric (cm, kg)", "US (ft, in, lb)", "I know my BMI"], horizontal=True,
                     key="units")
            if ss.units.startswith("Metric"):
                a, b = st.columns(2, gap="large")
                a.number_input("Height (cm)", 100.0, 250.0, step=0.5, key="h_cm")
                b.number_input("Weight (kg)", 25.0, 350.0, step=0.5, key="w_kg")
            elif ss.units.startswith("US"):
                a, b, c = st.columns(3, gap="large")
                a.number_input("Height (ft)", 3, 8, step=1, key="h_ft")
                b.number_input("Height (in)", 0, 11, step=1, key="h_in")
                c.number_input("Weight (lb)", 55.0, 770.0, step=1.0, key="w_lb")
            else:
                st.number_input("BMI (kg/m²)", 10.0, 100.0, step=0.1, key="bmi")
            try:
                bmi = current_bmi()
                if not 10 <= bmi <= 100:
                    raise ValueError(f"A BMI of {bmi:.1f} is not plausible. Please check the height and weight you entered.")
                st.caption(f"Your BMI: **{bmi:.1f}**")
            except ValueError as e:
                error = str(e)
                st.error(error)
            a, b = st.columns(2, gap="large")
            a.selectbox("Highest level of school completed", list(rm.EDUCATION), format_func=rm.EDUCATION.get, key="edu")
            b.selectbox("Annual household income", list(rm.INCOME), format_func=rm.INCOME.get, key="inc",
                        help="Income bands as asked in the 2015 survey.")
        elif step == 2:
            a, b = st.columns(2, gap="large")
            a.radio("High blood pressure?", ["No", "Yes"], horizontal=True, key="bp")
            b.radio("High blood cholesterol?", ["No", "Yes"], horizontal=True, key="chol")
            a.radio("Had a stroke?", ["No", "Yes"], horizontal=True, key="stroke")
            b.radio("Coronary heart disease or a heart attack?", ["No", "Yes"], horizontal=True, key="heart")
            a.radio("Have you had your cholesterol checked in the past 5 years?", ["No", "Yes"], horizontal=True,
                    key="cholcheck")
            b.radio("Do you have serious difficulty walking or climbing stairs?", ["No", "Yes"], horizontal=True,
                    key="walk")
        elif step == 3:
            st.select_slider("In general, your health is…", options=list(rm.GENHLTH), format_func=rm.GENHLTH.get,
                             key="gen")
            st.slider("In the past 30 days, how many days was your physical health not good?", 0, 30, key="phys")
            st.slider("In the past 30 days, how many days was your mental health not good?", 0, 30, key="ment")
        elif step == 4:
            a, b = st.columns(2, gap="large")
            a.radio("Have you smoked at least 100 cigarettes in your life?", ["No", "Yes"], horizontal=True, key="smoke",
                    help="About 5 packs.")
            b.radio("Any physical activity or exercise in the past 30 days, other than your job?", ["No", "Yes"],
                    horizontal=True, key="act")
            a.radio("Do you eat fruit at least once a day?", ["No", "Yes"], horizontal=True, key="fruit")
            b.radio("Do you eat vegetables at least once a day?", ["No", "Yes"], horizontal=True, key="veg")
            a.radio("Heavy drinking?", ["No", "Yes"], horizontal=True, key="alc",
                    help="More than 14 drinks a week for men, more than 7 a week for women.")
        else:
            a, b = st.columns(2, gap="large")
            a.radio("Do you have any health care coverage?", ["No", "Yes"], horizontal=True, key="cov")
            b.radio("In the past 12 months, did cost stop you from seeing a doctor when you needed to?", ["No", "Yes"],
                    horizontal=True, key="nodoc")
        st.progress(step / len(STEPS), text=f"{step} of {len(STEPS)} steps")
    st.write("")
    left, _, right = st.columns([1, 1.2, 1])
    if step == 1:
        left.button("←  Back to start", key="back", width="stretch", on_click=go, args=("home",))
    else:
        left.button("←  Back", key="back", width="stretch", on_click=go, args=("questions", step - 1))
    if step < len(STEPS):
        right.button("Next  →", type="primary", key="next", width="stretch", disabled=error is not None,
                     on_click=go, args=("questions", step + 1))
    else:
        right.button("See my results  →", type="primary", key="finish", width="stretch", on_click=go, args=("result",))
    footer()

# ================================================================== page 3: result
else:
    try:
        answers = answers_from_state()
        notes = rm.validate(answers)
    except ValueError as e:
        st.error(str(e))
        st.button("←  Edit my answers", key="edit_err", on_click=go, args=("questions", 1))
        st.stop()
    r = rm.assess(answers)
    pre_rec, dia_rec = PERF["recall"]["prediabetes"] * 100, PERF["recall"]["diabetes"] * 100
    if r.flag == "No diabetes":
        cls, head = "v-none", "No flag raised"
        body = (f"Under the model's decision rule, your answers do not trigger a prediabetes or diabetes flag. This does "
                f"not rule either out: the model flags {pre_rec:.0f}% of people with diagnosed prediabetes and "
                f"{dia_rec:.0f}% of people with diabetes.")
    elif r.flag == "Prediabetes":
        cls, head = "v-pre", "Flag: possible prediabetes"
        body = ("Your answers resemble those of respondents with prediabetes more than most. Consider asking a doctor about "
                f"a blood test. Among survey respondents flagged this way, about {PERF['precision']['prediabetes'] * 100:.0f} "
                "in 100 reported diagnosed prediabetes; many more may have had undiagnosed prediabetes, which the survey "
                "cannot show.")
    else:
        cls, head = "v-dia", "Flag: possible diabetes"
        body = ("Your answers resemble those of respondents with diabetes. Among survey respondents flagged this way, about "
                f"{PERF['precision']['diabetes'] * 100:.0f} in 100 reported diabetes. Please talk to a doctor about testing.")
    st.markdown(f"<div class='verdict {cls}'><div class='k'>Your result</div><div class='h'>{head}</div>"
                f"<div class='b'>{body}</div></div>", unsafe_allow_html=True)
    for n in notes:
        st.info(n)

    base = CFG["base_rates"]
    cards = []
    for c_, b_ in zip(rm.CLASSES, base):
        p = r.probabilities[c_]
        rel = "" if c_ == "No diabetes" else f" · you: <b>{r.relative_to_average[c_]:.1f}×</b> the average"
        cards.append(f"<div class='card' style='--c:{COLOR[c_]}'><div class='lab'>{c_}</div>"
                     f"<div class='val'>{p * 100:.1f}%</div><div class='track'><div style='width:{max(p * 100, 0.8):.1f}%;"
                     f"background:{COLOR[c_]}'></div></div><div class='avg'>Survey average: {b_ * 100:.1f}%{rel}</div></div>")
    st.markdown("<div class='cards'>" + "".join(cards) + "</div>", unsafe_allow_html=True)

    pp, pd_ = r.percentile["prediabetes"], r.percentile["diabetes"]
    st.markdown(f"""<div class="where"><h4>Where you stand among 50,736 survey respondents</h4>
  <div class="row"><div class="t">Prediabetes: your estimate is higher than <b>{pp:.0f}%</b> of respondents</div>
    <div class="scale"><div class="marker" style="left:{pp:.1f}%; --c:{COLOR['Prediabetes']}"></div></div>
    <div class="scale-l"><span>Lowest</span><span>Highest</span></div></div>
  <div class="row" style="margin-bottom:0.2rem"><div class="t">Diabetes: your estimate is higher than <b>{pd_:.0f}%</b> of respondents</div>
    <div class="scale"><div class="marker" style="left:{pd_:.1f}%; --c:{COLOR['Diabetes']}"></div></div>
    <div class="scale-l"><span>Lowest</span><span>Highest</span></div></div></div>""", unsafe_allow_html=True)

    with st.container(border=True, key="panel_explain"):
        st.markdown(f"<div class='qhead'><div class='ic'>{ic('bulb')}</div><div><h3>What drives your estimate</h3>"
                    "<div class='sub'>How much each answer moves your estimate compared with the average respondent "
                    "(exact SHAP values, log-odds against no diabetes). Orange raises it; blue lowers it.</div></div></div>",
                    unsafe_allow_html=True)
        tabs = st.tabs(["Prediabetes", "Diabetes"])
        for tab, key in zip(tabs, ["prediabetes", "diabetes"]):
            with tab:
                top = r.contributions[key][:8]
                df = pd.DataFrame({"Answer": [f"{rm.LABEL[f]}: {a}" for f, a, _ in top],
                                   "Effect": [c for _, _, c in top]})
                df["Direction"] = ["Raises" if c > 0 else "Lowers" for c in df.Effect]
                chart = (alt.Chart(df).mark_bar(cornerRadiusEnd=5)
                         .encode(x=alt.X("Effect:Q", title="Effect on log-odds (vs no diabetes)",
                                         axis=alt.Axis(labelFontSize=13, titleFontSize=15, grid=True)),
                                 y=alt.Y("Answer:N", sort=list(df.Answer), title=None,
                                         axis=alt.Axis(labelLimit=460, labelFontSize=15)),
                                 color=alt.Color("Direction:N", scale=alt.Scale(domain=["Raises", "Lowers"],
                                                                                range=["#e8710a", "#2a78d6"]),
                                                 legend=None),
                                 tooltip=["Answer", "Direction", alt.Tooltip("Effect:Q", format="+.3f")])
                         .properties(height=38 * len(df) + 20, background="#ffffff")
                         .configure_view(strokeWidth=0))
                st.altair_chart(chart, width="stretch")

    with st.expander("Your answers"):
        rows = [(rm.LABEL[f], rm.describe(f, answers[f])) for f in rm.FEATURES]
        rows[rm.FEATURES.index("BMI")] = (rm.LABEL["BMI"], f"{answers['BMI']:.1f} (used as {rm.survey_bmi(answers['BMI'])}, "
                                          "because the survey records whole numbers)")
        st.dataframe(pd.DataFrame(rows, columns=["Question", "Your answer"]), hide_index=True, width="stretch")
    with st.expander("About the model and its limits"):
        st.markdown(about_text())
    st.write("")
    a, _, b = st.columns([1, 0.6, 1])
    a.button("✎  Edit my answers", key="edit", width="stretch", on_click=go, args=("questions", 1))
    b.button("↺  Start a new assessment", type="primary", key="restart", width="stretch", on_click=go,
             args=("home",), kwargs={"reset": True})
    footer()
