import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path

DATA = Path(__file__).parent / "data"
st.set_page_config(page_title="Olist Delivery Analytics", page_icon="🚚", layout="wide")

state = pd.read_csv(DATA / "by_state.csv")
month = pd.read_csv(DATA / "by_month.csv", parse_dates=["month"])
reviews = pd.read_csv(DATA / "reviews.csv").set_index("is_late")

total_orders = state.orders.sum()
late_rate = state.late_orders.sum() / total_orders
review_on_time = reviews.loc[0, "avg_review"]
review_late = reviews.loc[1, "avg_review"]

st.title("🚚 Olist Late-Delivery Analytics")
st.caption("96k delivered orders from Brazilian e-commerce marketplace Olist, 2016–2018. "
           "Data: Olist public dataset on Kaggle (CC BY-NC-SA 4.0).")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered orders", f"{total_orders:,}")
c2.metric("Arrived late", f"{late_rate:.1%}")
c3.metric("Avg review: on time", f"{review_on_time:.2f} ★")
c4.metric("Avg review: late", f"{review_late:.2f} ★", f"{review_late - review_on_time:.2f}")

st.info(f"**1 in 12 orders arrives late, and those customers rate their experience "
        f"{review_on_time - review_late:.1f} stars lower.**")

left, right = st.columns(2)

with left:
    st.subheader("Late rate by customer state")
    min_orders = st.slider("Minimum orders per state", 0, 2000, 500, step=100)
    s = state[state.orders >= min_orders].sort_values("late_rate")
    fig = px.bar(s, x="late_rate", y="customer_state", orientation="h",
                 hover_data=["orders", "late_orders"],
                 labels={"late_rate": "Late rate", "customer_state": ""})
    fig.add_vline(x=late_rate, line_dash="dash", line_color="gray",
                  annotation_text="Average", annotation_position="bottom right")
    fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(fig)

with right:
    st.subheader("Late rate by month")
    fig = px.line(month, x="month", y="late_rate", markers=True, hover_data=["orders"],
                  labels={"late_rate": "Late rate", "month": ""})
    fig.add_annotation(x="2017-11-01", y=0.143, text="Black Friday peak", ay=-35)
    fig.add_annotation(x="2018-03-01", y=0.214, text="Feb–Mar 2018 disruption", ay=-35)
    fig.update_yaxes(tickformat=".0%", range=[0, 0.26])
    st.plotly_chart(fig)
    st.caption("Months with fewer than 500 orders are excluded to avoid misleading spikes.")