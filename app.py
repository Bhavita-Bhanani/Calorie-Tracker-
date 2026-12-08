import json
import os
import uuid
from datetime import date, timedelta

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Calorie Tracker", page_icon="🍽️", layout="centered")

DATA_FILE = "data.json"
MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]
ACTIVITY = {
    "Sedentary (little or no exercise)": 1.2,
    "Lightly active (exercise 1-3 days/week)": 1.375,
    "Moderately active (exercise 3-5 days/week)": 1.55,
    "Very active (exercise 6-7 days/week)": 1.725,
}
GOALS = {
    "Maintain weight": 0,
    "Gradual loss (about 0.5 kg per week)": -500,
    "Gradual gain (about 0.25 kg per week)": 300,
}
SAFE_MIN = {"Male": 1500, "Female": 1200}
GROQ_MODEL = "llama-3.1-8b-instant"  # free Groq model; change here if Groq retires it

# name, portion, grams, calories, protein (g), carbs (g), fat (g)  -- per one portion
FOODS = [
    ("Roti (chapati)", "1 medium", 40, 120, 3.5, 20, 3),
    ("Paratha (plain)", "1 medium", 80, 260, 5, 34, 11),
    ("Aloo paratha", "1 medium", 120, 300, 6, 42, 12),
    ("Naan", "1 piece", 90, 260, 8, 45, 5),
    ("White bread", "1 slice", 30, 80, 2.5, 15, 1),
    ("Plain rice (chawal)", "1 cup cooked", 160, 205, 4, 45, 0.5),
    ("Chicken biryani", "1 plate", 300, 490, 22, 60, 17),
    ("Pulao", "1 cup", 180, 270, 6, 40, 9),
    ("Khichdi", "1 bowl", 250, 300, 10, 50, 6),
    ("Daal (masoor/moong)", "1 bowl", 200, 230, 11, 28, 6),
    ("Daal chana", "1 bowl", 200, 260, 13, 33, 8),
    ("Chicken salan", "1 bowl", 200, 300, 24, 7, 19),
    ("Beef salan", "1 bowl", 200, 340, 25, 6, 24),
    ("Mutton karahi", "1 bowl", 200, 380, 26, 6, 28),
    ("Keema", "1 bowl", 200, 350, 26, 6, 25),
    ("Nihari", "1 bowl", 250, 450, 30, 10, 32),
    ("Haleem", "1 bowl", 250, 350, 22, 32, 15),
    ("Aloo gobi", "1 bowl", 200, 180, 4, 22, 8),
    ("Bhindi (okra) sabzi", "1 bowl", 150, 140, 3, 12, 9),
    ("Saag", "1 bowl", 150, 170, 5, 10, 12),
    ("Mixed vegetable sabzi", "1 bowl", 200, 160, 4, 18, 8),
    ("Chana chaat", "1 plate", 150, 220, 9, 32, 6),
    ("Dahi (yogurt)", "1 small bowl", 100, 60, 3.5, 4.7, 3.3),
    ("Raita", "1 small bowl", 100, 70, 3, 5, 4),
    ("Lassi (sweet)", "1 glass", 250, 220, 7, 35, 5),
    ("Chai with milk and sugar", "1 cup", 150, 80, 2.5, 10, 3),
    ("Chai with milk, no sugar", "1 cup", 150, 45, 2.5, 4, 2.5),
    ("Milk (full cream)", "1 glass", 250, 160, 8, 12, 9),
    ("Egg (boiled)", "1 large", 50, 78, 6.3, 0.6, 5.3),
    ("Egg (fried)", "1 large", 46, 90, 6, 0.4, 7),
    ("Omelette", "2 eggs", 120, 200, 13, 2, 15),
    ("Samosa", "1 piece", 80, 220, 4, 22, 13),
    ("Pakora", "4 pieces", 80, 230, 6, 20, 14),
    ("Chicken tikka", "2 pieces", 100, 170, 25, 2, 7),
    ("Seekh kabab", "1 piece", 70, 160, 10, 3, 12),
    ("Shami kabab", "1 piece", 50, 110, 6, 7, 6),
    ("Chicken paratha roll", "1 roll", 200, 450, 22, 45, 20),
    ("Fish fry", "1 piece", 100, 220, 20, 8, 12),
    ("French fries", "1 small", 100, 310, 3.4, 41, 15),
    ("Banana", "1 medium", 120, 105, 1.3, 27, 0.4),
    ("Apple", "1 medium", 180, 95, 0.5, 25, 0.3),
    ("Mango", "1 cup slices", 165, 100, 1.4, 25, 0.6),
    ("Orange", "1 medium", 130, 62, 1.2, 15, 0.2),
    ("Dates (khajoor)", "3 pieces", 60, 165, 1, 45, 0.1),
    ("Almonds", "10 pieces", 12, 70, 2.5, 2.6, 6),
    ("Peanuts", "1 handful", 30, 170, 7.5, 5, 14),
    ("Sooji halwa", "1 serving", 100, 300, 3, 45, 13),
    ("Gulab jamun", "1 piece", 50, 150, 2, 22, 6),
    ("Kheer", "1 bowl", 150, 230, 6, 35, 7),
    ("Jalebi", "2 pieces", 50, 190, 1, 30, 8),
    ("Tea biscuits", "2 pieces", 16, 70, 1, 11, 2.5),
    ("Soft drink", "1 can", 330, 140, 0, 35, 0),
    ("Cooking oil / ghee", "1 teaspoon", 5, 45, 0, 0, 5),
]
BASE_FOODS = [
    {"name": n, "portion": p, "grams": g, "kcal": k, "protein": pr, "carbs": c, "fat": f, "custom": False}
    for n, p, g, k, pr, c, f in FOODS
]

# ---------- Large buttons ----------
st.markdown(
    """
    <style>
    div.stButton > button, div.stFormSubmitButton > button {
        font-size: 1.15rem; padding: 0.7rem 1.2rem; width: 100%; border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Saving and loading ----------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"profile": {}, "custom_foods": [], "log": []}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.data, f, indent=2)


if "data" not in st.session_state:
    st.session_state.data = load_data()
data = st.session_state.data


def all_foods():
    return BASE_FOODS + data["custom_foods"]


# ---------- Calculation ----------
def calculate_target(p):
    """Returns (result_dict, message). result_dict is None if no target should be given."""
    if p["age"] < 18:
        return None, "Calorie targets are not given for people under 18. Please ask a doctor or dietitian."
    if p.get("pregnant_or_breastfeeding"):
        return None, "Calorie targets are not given during pregnancy or breastfeeding. Please ask a dietitian."
    sex_term = 5 if p["sex"] == "Male" else -161
    bmr = 10 * p["weight"] + 6.25 * p["height_cm"] - 5 * p["age"] + sex_term
    factor = ACTIVITY[p["activity"]]
    tdee = bmr * factor
    adjust = GOALS[p["goal"]]
    target = tdee + adjust
    minimum = SAFE_MIN[p["sex"]]
    raised = target < minimum
    if raised:
        target = minimum
    result = {
        "bmr": bmr, "factor": factor, "tdee": tdee, "adjust": adjust,
        "target": round(target), "minimum": minimum, "raised": raised, "sex_term": sex_term,
    }
    return result, ""


def macro_targets(kcal):
    # 20% protein, 50% carbs, 30% fat
    return {"protein": kcal * 0.20 / 4, "carbs": kcal * 0.50 / 4, "fat": kcal * 0.30 / 9}


def day_entries(day):
    return [e for e in data["log"] if e["date"] == day.isoformat()]


def totals(entries):
    t = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for e in entries:
        for k in t:
            t[k] += e["servings"] * e[k]
    return t


def ask_groq(prompt):
    try:
        from groq import Groq
        key = None
        try:
            key = st.secrets["GROQ_API_KEY"]
        except Exception:
            key = os.environ.get("GROQ_API_KEY")
        if not key:
            return "Groq API key not found. Add GROQ_API_KEY in Streamlit secrets."
        client = Groq(api_key=key)
        reply = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a kind, practical nutrition helper for Pakistani home cooking. Never shame the user. Keep answers short."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.6,
            max_tokens=400,
        )
        return reply.choices[0].message.content
    except Exception as e:
        return f"Could not get ideas right now ({e})."


# ---------- Page ----------
st.title("🍽️ Calorie Tracker")
st.caption("Made for Pakistani meals in household portions. Change Light/Dark mode from the Settings menu (top right).")
tab_profile, tab_log, tab_dash, tab_custom = st.tabs(["Profile", "Food Log", "Dashboard", "My Foods"])

# ---------- Profile ----------
with tab_profile:
    st.subheader("Your profile")
    p = data["profile"]
    age = st.number_input("Age (years)", 1, 120, int(p.get("age", 25)))
    sex = st.radio("Sex", ["Male", "Female"], index=["Male", "Female"].index(p.get("sex", "Male")), horizontal=True)
    preg = False
    if sex == "Female":
        preg = st.checkbox("I am pregnant or breastfeeding", value=p.get("pregnant_or_breastfeeding", False))
    unit = st.radio("Height unit", ["cm", "ft/in"], horizontal=True)
    if unit == "cm":
        height_cm = st.number_input("Height (cm)", 50.0, 250.0, float(p.get("height_cm", 165.0)))
    else:
        c1, c2 = st.columns(2)
        feet = c1.number_input("Feet", 1, 8, 5)
        inches = c2.number_input("Inches", 0, 11, 6)
        height_cm = (feet * 12 + inches) * 2.54
    weight = st.number_input("Weight (kg)", 20.0, 300.0, float(p.get("weight", 65.0)))
    act_list = list(ACTIVITY)
    activity = st.selectbox("Activity level", act_list, index=act_list.index(p.get("activity", act_list[0])))
    goal_list = list(GOALS)
    goal = st.selectbox("Goal", goal_list, index=goal_list.index(p.get("goal", goal_list[0])))

    if st.button("Save profile and calculate"):
        data["profile"] = {
            "age": age, "sex": sex, "height_cm": round(height_cm, 1), "weight": weight,
            "activity": activity, "goal": goal, "pregnant_or_breastfeeding": preg,
        }
        save_data()
        st.success("Profile saved.")

    if data["profile"]:
        res, msg = calculate_target(data["profile"])
        if res is None:
            st.warning(msg)
        else:
            pr = data["profile"]
            st.markdown("### How your target is calculated")
            st.write(
                f"**Step 1 - BMR (Mifflin-St Jeor):** 10 × {pr['weight']} + 6.25 × {pr['height_cm']} "
                f"− 5 × {pr['age']} {'+' if res['sex_term'] > 0 else '−'} {abs(res['sex_term'])} = **{res['bmr']:.0f} kcal**"
            )
            st.write(f"**Step 2 - Activity factor:** {res['bmr']:.0f} × {res['factor']} = **{res['tdee']:.0f} kcal**")
            st.write(f"**Step 3 - Goal adjustment:** {res['tdee']:.0f} {res['adjust']:+d} kcal")
            if res["raised"]:
                st.info(f"This was below the safe minimum, so your target is set to {res['minimum']} kcal.")
            st.success(f"Your daily target: **{res['target']} kcal**")

# ---------- Food Log ----------
with tab_log:
    st.subheader("Food log")
    day = st.date_input("Date", date.today(), key="log_date")
    foods = all_foods()
    c1, c2 = st.columns(2)
    meal = c1.selectbox("Meal", MEALS)
    servings = c2.number_input("Number of portions", 0.25, 20.0, 1.0, 0.25)
    food = st.selectbox("Food", foods, format_func=lambda f: f"{f['name']} ({f['portion']}, {f['grams']} g) - {f['kcal']} kcal")
    st.caption(
        f"{servings} × {food['portion']} = {food['kcal'] * servings:.0f} kcal | "
        f"Protein {food['protein'] * servings:.1f} g | Carbs {food['carbs'] * servings:.1f} g | Fat {food['fat'] * servings:.1f} g"
    )
    if st.button("Add to log"):
        data["log"].append({
            "id": uuid.uuid4().hex, "date": day.isoformat(), "meal": meal, "name": food["name"],
            "portion": food["portion"], "servings": servings, "kcal": food["kcal"],
            "protein": food["protein"], "carbs": food["carbs"], "fat": food["fat"],
        })
        save_data()
        st.rerun()

    st.markdown(f"### {day.strftime('%A, %d %B %Y')}")
    entries = day_entries(day)
    if not entries:
        st.info("Nothing logged for this day yet.")
    for m in MEALS:
        meal_entries = [e for e in entries if e["meal"] == m]
        if not meal_entries:
            continue
        st.markdown(f"**{m}** - {sum(e['servings'] * e['kcal'] for e in meal_entries):.0f} kcal")
        for e in meal_entries:
            with st.expander(f"{e['name']} × {e['servings']} - {e['servings'] * e['kcal']:.0f} kcal"):
                new_s = st.number_input("Portions", 0.25, 20.0, float(e["servings"]), 0.25, key=f"s_{e['id']}")
                new_m = st.selectbox("Meal", MEALS, index=MEALS.index(e["meal"]), key=f"m_{e['id']}")
                b1, b2 = st.columns(2)
                if b1.button("Save changes", key=f"save_{e['id']}"):
                    e["servings"], e["meal"] = new_s, new_m
                    save_data()
                    st.rerun()
                if b2.button("Delete", key=f"del_{e['id']}"):
                    data["log"] = [x for x in data["log"] if x["id"] != e["id"]]
                    save_data()
                    st.rerun()

# ---------- Dashboard ----------
with tab_dash:
    st.subheader("Today")
    today_totals = totals(day_entries(date.today()))
    res = None
    if data["profile"]:
        res, msg = calculate_target(data["profile"])
        if res is None:
            st.warning(msg)
    else:
        st.info("Fill in your profile first to see your target.")

    if res:
        target = res["target"]
        remaining = target - today_totals["kcal"]
        m1, m2, m3 = st.columns(3)
        m1.metric("Eaten", f"{today_totals['kcal']:.0f} kcal")
        m2.metric("Target", f"{target} kcal")
        m3.metric("Remaining", f"{max(remaining, 0):.0f} kcal")
        st.progress(min(today_totals["kcal"] / target, 1.0))
        if remaining < 0:
            st.info(f"You are {abs(remaining):.0f} kcal above today's target. That is okay - tomorrow is a fresh day.")
        goals = macro_targets(target)
        st.markdown("**Macros (grams)**")
        k1, k2, k3 = st.columns(3)
        k1.metric("Protein", f"{today_totals['protein']:.0f} / {goals['protein']:.0f}")
        k2.metric("Carbs", f"{today_totals['carbs']:.0f} / {goals['carbs']:.0f}")
        k3.metric("Fat", f"{today_totals['fat']:.0f} / {goals['fat']:.0f}")
        st.caption("Macro goals use a simple split: 20% protein, 50% carbs, 30% fat.")
    else:
        st.metric("Eaten today", f"{today_totals['kcal']:.0f} kcal")

    st.markdown("### Last 7 days")
    days = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]
    trend = pd.DataFrame({"Calories": [totals(day_entries(d))["kcal"] for d in days]}, index=[d.strftime("%a %d") for d in days])
    st.bar_chart(trend)

    if res:
        st.markdown("### Meal ideas")
        if st.button("Suggest Pakistani meal ideas for what is left today"):
            left = max(res["target"] - today_totals["kcal"], 0)
            with st.spinner("Thinking..."):
                st.write(ask_groq(
                    f"I have about {left:.0f} kcal left today. Suggest 3 simple Pakistani meal or snack ideas "
                    f"with approximate calories and household portions."
                ))

# ---------- Custom foods ----------
with tab_custom:
    st.subheader("Add your own food")
    with st.form("custom_food", clear_on_submit=True):
        name = st.text_input("Food name")
        portion = st.text_input("Portion (for example: 1 bowl)")
        grams = st.number_input("Grams per portion", 1.0, 2000.0, 100.0)
        kcal = st.number_input("Calories per portion", 0.0, 3000.0, 100.0)
        protein = st.number_input("Protein (g)", 0.0, 300.0, 0.0)
        carbs = st.number_input("Carbs (g)", 0.0, 500.0, 0.0)
        fat = st.number_input("Fat (g)", 0.0, 300.0, 0.0)
        if st.form_submit_button("Add food"):
            if name.strip() and portion.strip():
                data["custom_foods"].append({
                    "name": name.strip(), "portion": portion.strip(), "grams": grams, "kcal": kcal,
                    "protein": protein, "carbs": carbs, "fat": fat, "custom": True,
                })
                save_data()
                st.success(f"{name} added.")
            else:
                st.error("Please enter a name and a portion.")

    if data["custom_foods"]:
        st.markdown("### Your foods")
        for i, f in enumerate(data["custom_foods"]):
            a, b = st.columns([4, 1])
            a.write(f"**{f['name']}** ({f['portion']}) - {f['kcal']:.0f} kcal")
            if b.button("Delete", key=f"cf_{i}"):
                data["custom_foods"].pop(i)
                save_data()
                st.rerun()
