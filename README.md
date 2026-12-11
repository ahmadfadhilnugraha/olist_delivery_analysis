# 🚚 Olist Late-Delivery Analytics

**Live dashboard:** https://olistdeliveryanalysis-fadhilnugraha.streamlit.app/
*(If the app is asleep, click "Yes, get this app back up" and wait ~30 seconds.)*

An end-to-end analysis of late deliveries across 96,000 orders from Olist, a Brazilian e-commerce marketplace: from root-cause analysis to a deployed model that flags high-risk orders at checkout.

## The business problem

**1 in 12 orders (8.1%) arrives late, and those customers rate their experience 2.57★ vs. 4.29★ for on-time orders.** Late delivery isn't just an operations metric; it directly damages customer satisfaction.

This project answers three questions:
1. Where and when do late deliveries happen?
2. Are they caused by slow delivery, or by unrealistic promises?
3. Can we identify risky orders at the moment of purchase?

## Key findings

- **Promises are heavily padded.** Olist typically promises ~24 days and delivers in ~12, so an order is only late when something goes seriously wrong.
- **Lateness depends on the buffer, not speed.** Some of the slowest states (e.g., PA, ~24 days) are only moderately late, while Rio de Janeiro, close to São Paulo with average delivery times, is late 13.5% of the time vs. 5.9% for São Paulo and accounts for roughly one-fifth of all late orders.
- **Each spike had a different cause:**
  - Nov 2017 (14% late): delivery slowed ~3.5 days during the Black Friday peak while promises stayed the same.
  - Mar 2018 (21% late): delivery slowdown *and* tighter promises at the same time.
  - Aug 2018 (10% late): fastest delivery on record, yet lateness rose because promises were cut to ~16 days.

![Late rate by month](reports/figures/late_by_month.png)

## Predictive model

**Goal:** flag orders likely to arrive late, using only information available at checkout.

**Approach:**
- 13 features: promised delivery time, seller/customer state, seller-customer distance (haversine), order contents, purchase timing
- **No data leakage:** everything that happens after purchase (carrier handoff, delivery date, reviews) is excluded
- **Time-based split:** trained on orders before Apr 2018, feature decisions made on a validation set (Apr–May 2018), final evaluation on a locked test set (Jun–Aug 2018)
- Compared logistic regression and gradient boosting; logistic regression performed best on validation and is easier to explain

**Results on the test set:** ROC-AUC 0.715, PR-AUC 0.113 (2× the random baseline of 0.055).

In business terms, orders are grouped into three risk tiers:

| Risk tier | Share of orders | Late rate | Share of all late orders |
|---|---|---|---|
| High | 40% | ~10% | **74%** |
| Medium | 30% | ~3.5% | 19% |
| Low | 30% | ~1% | 6% |

**By monitoring the 40% of orders flagged high-risk, an operations team covers three-quarters of all late deliveries.**

**An idea that didn't work:** I tested each seller's historical late rate as a feature. It didn't improve validation performance, most likely because recent seller history was dominated by the Feb–Mar 2018 network-wide disruption, making sellers look unreliable when the cause was systemic.

## Recommendations

1. **Monitor the high-risk tier proactively**, e.g., prioritize these orders for carrier follow-up.
2. **Set route-aware promises.** Rio de Janeiro's lateness suggests its promises don't reflect real last-mile conditions.
3. **Retrain regularly.** Model performance dropped between the validation and test periods as conditions changed (distribution shift).

## Limitations

- The model separates safe from risky orders well, but doesn't rank reliably *within* the high-risk tier.
- Scores are relative, not calibrated probabilities (the model uses balanced class weights), so the dashboard shows tiers.
- Aug 2018 is the last month in the data; some slow orders hadn't been delivered yet, which may bias that month.
- The model assigns *lower* risk to orders with more items, which is counterintuitive and worth further investigation. The dashboard limits inputs to realistic ranges to avoid extrapolation.

## Dashboard

Three pages: **Overview** (KPIs and trends), **Root causes** (promise vs. reality), and **Risk predictor** (route-aware risk tiers, with warnings for routes with little data).

## Project structure

```
├── app/                  # Streamlit dashboard
│   ├── Overview.py
│   ├── pages/            # Root causes, Risk predictor
│   └── data/             # Pre-aggregated summary data for the app
├── notebooks/            # EDA and modeling
├── src/                  # Data loading, feature building, dashboard export
├── models/               # Trained model
└── reports/figures/      # Charts
```

## How to run locally

1. Download the [Olist dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and unzip it into `data/raw/`
2. `pip install -r requirements.txt`
3. `python src/load_data.py` → `python src/build_features.py` → `python src/export_dashboard_data.py`
4. `streamlit run app/Overview.py`

## Tools

Python, DuckDB (SQL), pandas, scikit-learn, Plotly, Streamlit, GitHub Codespaces

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed CC BY-NC-SA 4.0.

## Author

**Ahmad Fadhil Nugraha**: Process Improvement Supervisor in logistics operations, with a background in mechanical engineering and manufacturing.
[LinkedIn](https://www.linkedin.com/in/ahmadfadhilnugraha/)