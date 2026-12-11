import joblib
import numpy as np
import pandas as pd
import streamlit as st
from datetime import date, time
from pathlib import Path

APP = Path(__file__).parent.parent
st.set_page_config(page_title="Risk predictor", page_icon="🎯", layout="wide")
MIN_ROUTE_ORDERS = 30

@st.cache_resource
def load_model():
    return joblib.load(APP.parent / "models" / "late_model.joblib")

@st.cache_data
def load_reference():
    routes = pd.read_csv(APP / "data" / "routes.csv")
    ranges = pd.read_csv(APP / "data" / "ranges.csv", index_col=0)
    return routes, ranges

bundle = load_model()
model, th = bundle["model"], bundle["thresholds"]
routes, ranges = load_reference()

def bounded_input(label, col, default, step, is_int=False):
    lo, hi = ranges.loc[col, "lo"], ranges.loc[col, "hi"]
    if is_int:
        lo = int(np.floor(lo))
        hi = max(int(np.ceil(hi)), lo + 1)
        return st.number_input(label, lo, hi, int(np.clip(default, lo, hi)), step=1)
    return st.number_input(label, float(lo), float(hi), float(np.clip(default, lo, hi)), step=step)

st.title("🎯 Late-delivery risk predictor")
st.markdown("Pick a route and enter what is known at checkout, and the model places the order in a "
            "risk tier. On held-out test orders (Jun–Aug 2018), the **high-risk tier covered 40% of "
            "orders but contained 74% of all late deliveries.**")

# Route selection sits outside the form so the route info updates immediately
customer_states = sorted(routes.customer_state.unique())
seller_states = sorted(routes.seller_state.unique())
c1, c2 = st.columns(2)
seller_state = c1.selectbox("Seller state", seller_states, index=seller_states.index("SP"))
customer_state = c2.selectbox("Customer state", customer_states, index=customer_states.index("RJ"))

route = routes[(routes.seller_state == seller_state) & (routes.customer_state == customer_state)]
if route.empty or route.distance_km.isna().all():
    st.warning(f"No delivered orders from {seller_state} to {customer_state} exist in the data, "
               "so the model can't assess this route. Try another combination.")
    st.stop()

route = route.iloc[0]
st.caption(f"Route {seller_state} → {customer_state}: {int(route.orders):,} historical orders, "
           f"typical distance {route.distance_km:,.0f} km, typical promise {route.promised_days:.0f} days.")
if route.orders < MIN_ROUTE_ORDERS:
    st.warning(f"⚠️ Low confidence: only {int(route.orders)} orders on this route in the data, "
               "so the model has little to learn from. Treat the result with caution.")

with st.form("order"):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Promise and timing**")
        lo, hi = int(ranges.loc["promised_days", "lo"]), int(ranges.loc["promised_days", "hi"])
        promised_days = st.slider("Promised delivery time (days)", lo, hi,
                                  int(np.clip(round(route.promised_days), lo, hi)))
        purchase_date = st.date_input("Purchase date", date(2018, 6, 15))
        purchase_time = st.time_input("Purchase time", time(15, 0))
    with c2:
        st.markdown("**Order contents**")
        n_items = bounded_input("Items", "n_items", 1, 1, is_int=True)
        total_price = bounded_input("Total price (R$)", "total_price", 100.0, 10.0)
        total_freight = bounded_input("Freight (R$)", "total_freight", 18.0, 1.0)
        total_weight_g = bounded_input("Weight (g)", "total_weight_g", 750.0, 50.0)
        total_volume_cm3 = bounded_input("Volume (cm³)", "total_volume_cm3", 7000.0, 500.0)
    submitted = st.form_submit_button("Assess risk", type="primary")

if submitted:
    row = pd.DataFrame([{
        "customer_state": customer_state,
        "seller_state": seller_state,
        "purchase_month": purchase_date.month,
        "purchase_dow": (purchase_date.weekday() + 1) % 7,  # match DuckDB: Sunday = 0
        "purchase_hour": purchase_time.hour,
        "promised_days": promised_days,
        "same_state": int(customer_state == seller_state),
        "n_items": n_items,
        "n_sellers": 1,
        "total_price": total_price,
        "total_freight": total_freight,
        "freight_ratio": total_freight / total_price,
        "total_weight_g": total_weight_g,
        "total_volume_cm3": total_volume_cm3,
        "distance_km": route.distance_km,
    }])
    score = model.predict_proba(row[bundle["cat_cols"] + bundle["num_cols"]])[:, 1][0]

    if score >= th["high"]:
        st.error("### 🔴 High risk\nOrders in this tier arrived late about **10%** of the time "
                 "in testing. Worth proactive monitoring.")
    elif score >= th["low"]:
        st.warning("### 🟡 Medium risk\nOrders in this tier arrived late about **3.5%** of the "
                   "time in testing.")
    else:
        st.success("### 🟢 Low risk\nOrders in this tier arrived late only about **1%** of the "
                   "time in testing.")

    st.caption("The model gives a relative risk score, not a true probability (it was trained with "
               "balanced class weights), so results are shown as tiers. Inputs are limited to the "
               "range covering 98% of real orders, because the model is unreliable outside it.")