import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
st.set_page_config(page_title="Root causes", page_icon="🔍", layout="wide")

month = pd.read_csv(DATA / "by_month.csv", parse_dates=["month"])
state = pd.read_csv(DATA / "by_state.csv")

st.title("🔍 Why are orders late?")
st.markdown("Olist shows customers a promised delivery date at checkout. An order is late only when "
            "delivery takes longer than that promise, so lateness depends on the **buffer** between "
            "promise and reality, not on speed alone.")

st.subheader("Promise vs. reality, by month")
m = month.melt(id_vars="month", value_vars=["promised_days", "actual_days"],
               var_name="measure", value_name="days")
m["measure"] = m.measure.map({"promised_days": "Promised", "actual_days": "Actual"})
fig = px.line(m, x="month", y="days", color="measure", markers=True,
              labels={"days": "Days from purchase", "month": "", "measure": ""})
st.plotly_chart(fig)

c1, c2, c3 = st.columns(3)
c1.markdown("**Nov 2017: delivery slowdown.** The promise stayed the same, but delivery "
            "took ~3.5 days longer during the Black Friday peak. Late rate: 14%.")
c2.markdown("**Mar 2018: a double hit.** Delivery was still slow *and* promises got tighter. "
            "Late rate peaked at 21%.")
c3.markdown("**Aug 2018: tighter promises alone.** Delivery was the fastest on record, yet "
            "lateness rose to 10% because the promise was cut to ~16 days.")
st.caption("Aug 2018 is the last month in the dataset, so some slow orders may not have been "
           "delivered yet when the data was collected.")

st.subheader("Slow doesn't mean late")
s = state[state.orders >= 500]
fig = px.scatter(s, x="actual_days", y="late_rate", size="orders", text="customer_state",
                 size_max=50, hover_data=["orders", "promised_days"],
                 labels={"actual_days": "Average delivery time (days)", "late_rate": "Late rate"})
fig.update_traces(textposition="top center")
fig.update_yaxes(tickformat=".0%")
fig.update_layout(legend=dict(orientation="h", y=1.1, x=0))
st.plotly_chart(fig)
st.markdown("Each bubble is a state, sized by order volume. **Rio de Janeiro (RJ)** stands out: "
            "average delivery time is unremarkable, yet its late rate is more than double São "
            "Paulo's. Meanwhile **PA** is among the slowest states but only moderately late. "
            "Distance alone doesn't explain lateness; the accuracy of the promise does.")