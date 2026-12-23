
# Zippto Night Owl — Business Intelligence & Experiment Analysis

**AccioJob India AI Open | Round 2 | Data Analyst (Gen AI)**

Developed by **Sattar Baig**

## Live Project

- [Interactive Streamlit Dashboard](https://zippto-night-owl-sattar.streamlit.app/)
- [Final Professional Report](reports/Zippto_Night_Owl_Final_Report.pdf)
- [Complete Analysis Notebook](notebooks/Zippto_Night_Owl_Analysis.ipynb)
- [CFO Decision Memo](reports/CFO_Memo.md)
- [Responsible AI Judgment](reports/AI_Judgment.md)

## Business Problem

Zippto, a 10-minute grocery delivery platform, introduced midnight-to-4 AM delivery across four cities. A randomised free-delivery experiment was conducted to evaluate customer adoption and profitability.

This project investigates whether night delivery creates sustainable business value or generates operational losses that outweigh customer engagement benefits.

The analysis considers customer behaviour, operational performance, contribution margin and the incremental impact of free delivery.

## Project Objectives

- Clean and validate transactional data.
- Correct mixed UTC and IST timestamps.
- Evaluate daytime and night-time unit economics.
- Answer 12 business questions using reproducible SQL.
- Measure the causal impact of free delivery.
- Investigate customer retention and promotional novelty.
- Develop an interactive business intelligence dashboard.
- Forecast four weeks of night delivery demand.
- Provide an evidence-based CFO recommendation.

## Dataset Overview

| Attribute | Details |
|---|---|
| Raw order rows | 340,249 |
| Cleaned delivered orders | 316,981 |
| Analysis period | 16 weeks |
| Cities | Bengaluru, Mumbai, Hyderabad, Gurugram |
| Night delivery launch | 28 September 2026 |
| Night delivery window | 00:00–04:00 IST, excluding 04:00 |
| Experiment population | 42,000 assigned users |
| Experiment groups | Control and Free Delivery |

The analysis uses cleaned, delivered orders. Refund transactions are linked to their original orders, and timestamps are standardised to Indian Standard Time before classification.

## Key Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Duplicate rows removed | 3,702 |
| Raw UTC timestamp rows | 102,224 |
| Post-launch delivered orders | 173,726 |
| Post-launch gross GMV | ₹9.70 Cr |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Night average order value | ₹475.08 |
| Day average order value | ₹575.30 |
| Night contribution margin per order | −₹21.52 |
| Day contribution margin per order | ₹97.17 |
| Night repeat rate | 85.72% |
| Night on-time delivery rate | 80.31% |
| Free-delivery frequency lift | +14.85% |

Night delivery demonstrates strong customer engagement but remains contribution-margin negative after accounting for night store operating costs.

## Experiment Results

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Night customer conversion | 21.18% | 21.53% |
| Night contribution margin per order | −₹8.31 | −₹32.91 |

### Statistical Interpretation

- Sample ratio mismatch test: p = 0.339.
- Night order frequency increased by 14.85%.
- The frequency improvement was statistically significant.
- The 95% confidence interval for incremental frequency was approximately 0.067 to 0.126 orders per assigned user.
- Conversion and average order value improvements were not statistically significant.
- The free-delivery promotion reduced contribution margin.
- The frequency lift declined from 36.57% in the first week to approximately zero in the eighth week.

The experiment supports a short-term frequency benefit from free delivery, but does not establish that the promotion creates sustainable long-term profitability.

## Analytical Deliverables

| Module | Deliverable |
|---|---|
| M1 | Data quality audit, duplicate removal, refund handling and timezone correction |
| M2 | Unit economics and store-night profitability |
| M3 | Twelve business questions with SQL queries |
| M4 | Randomisation checks, experiment analysis, significance tests and confidence intervals |
| M5 | Interactive Streamlit dashboard |
| M6 | CFO decision memo |
| M7 | Responsible AI usage, validation and analytical judgment |

## Interactive Dashboard

[Open the Live Dashboard](https://zippto-night-owl-sattar.streamlit.app/)

The dashboard provides seven analytical sections.

| Section | Functionality |
|---|---|
| Overview | Executive KPIs, GMV, orders, day versus night performance and weekly trends |
| Unit Economics | Revenue, operating costs, contribution margin and city-level profitability |
| Customers | Repeat behaviour, average order value and customer engagement |
| A/B Experiment | Experiment performance, statistical results and weekly novelty effects |
| Store Drill-down | Store-level order volume, operating performance and profitability |
| Forecast & Habit | Four-week demand forecast and daytime customer spillover analysis |
| Ask the Data | Filter-aware KPI questions and validated business answers with SQL |

### Interactive Filters

- City
- Hour band
- Week range
- Experiment group
- Reset filters

The dashboard supports drill-down analysis and presents monetary values in Indian currency format, including compact GMV values and their exact amounts.

Historical experiment results and verified SQL answers retain their original analytical scope where applicable.

### Dashboard Validation

The following checks were performed during dashboard development and testing.

| Validation Check | Status |
|---|---|
| Dashboard loads successfully | Passed |
| Executive KPI calculations | Passed |
| City and hour-band filtering | Passed |
| Week and experiment-group filtering | Passed |
| Negative contribution margin display | Passed |
| Filter reset functionality | Passed |
| Empty filter selection handling | Passed |
| Store drill-down | Tested |
| Forecast and habit analysis | Tested |
| Filter-aware question answering | Passed |
| Validated SQL answer retrieval | Passed |
| Public dashboard deployment | Completed |

## Bonus Analysis

### 1. Customer Habit and Daytime Spillover

Customer ordering behaviour was compared before and after the launch of night delivery.

The analysis found no statistically significant evidence that the free-delivery experiment increased daytime ordering. Observational differences between night and non-night customers should not be interpreted as causal effects.

### 2. Four-Week Night Demand Forecast

A Holt-Winters forecasting model was evaluated using chronological training and validation periods and compared with a seasonal naive baseline.

| Forecast Evaluation | Result |
|---|---:|
| Validation MAE | 15.49 orders |
| Validation RMSE | 20.27 orders |
| Validation WAPE | 3.05% |
| Four-week forecast | Approximately 14,157 night orders |

The forecast estimates demand under existing operating conditions. Changes to pricing, delivery fees or store availability could affect future demand.

### 3. Ask-the-Data Assistant

The dashboard includes a rule-based natural-language question answering feature with two modes:

- Filter-aware questions calculated using the selected dashboard data.
- Verified business questions with precomputed answers and supporting SQL queries.

The assistant uses reproducible calculations rather than generating unsupported numerical results. It does not execute arbitrary SQL or function as a general-purpose large language model.

## Business Recommendation

**Continue night delivery selectively, discontinue blanket free-delivery subsidies and improve store-level profitability before expanding.**

The recommendation is supported by three primary findings:

1. Night orders generate an average contribution loss of ₹21.52 per order, compared with a positive daytime margin of ₹97.17.
2. Free delivery increases night order frequency by 14.85%, but worsens contribution margin.
3. Promotional effectiveness declines substantially over the eight-week experiment.

Priority actions:

- Review loss-making night operations in Hyderabad and Gurugram.
- Evaluate targeted promotions instead of universal fee waivers.
- Optimise rider utilisation and store operating costs.
- Monitor repeat behaviour and incremental customer profitability.
- Conduct additional controlled experiments before expanding.

## Analytical Limitations

- The randomised experiment measures the effect of free delivery, not the causal effect of launching night delivery.
- The eight-week post-launch observation period may not capture long-term customer lifetime value.
- Shared store operating costs complicate experiment-group profitability comparisons.
- Observational customer comparisons may contain selection bias.
- Forecasts are conditional on historical demand patterns and existing operating policies.

## Technology Stack

- Python
- Pandas and NumPy
- SQL
- SciPy
- Scikit-learn
- Statsmodels
- Matplotlib and Plotly
- Streamlit
- Google Colab
- GitHub

## Repository Structure

```text
zippto-night-owl-analysis/
├── .streamlit/
│   └── config.toml
├── dashboard_data/
├── notebooks/
│   └── Zippto_Night_Owl_Analysis.ipynb
├── reports/
│   ├── CFO_Memo.md
│   ├── AI_Judgment.md
│   └── Zippto_Night_Owl_Final_Report.pdf
├── app.py
├── requirements.txt
└── README.md
```

## Run the Dashboard Locally

Clone the repository:

```bash
git clone https://github.com/sattarbaigp-oss/zippto-night-owl-analysis.git
```

Navigate to the project directory:

```bash
cd zippto-night-owl-analysis
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the application:

```bash
streamlit run app.py
```

## Responsible AI Usage

Generative AI assisted with coding, debugging, statistical methods, dashboard development and documentation.

Analytical outputs were checked against the supplied dataset using independent calculations, SQL queries, statistical tests and manual validation.

An important correction involved standardising UTC and IST timestamps before identifying night orders. This demonstrated why AI-generated analytical logic must be reviewed against the business definitions and source data.

AI was used as an analytical support tool, not as a substitute for evidence or human judgment.

Further details are available in the [Responsible AI Judgment](reports/AI_Judgment.md).

## Author

**Sattar Baig**

B.Tech — Computer Science and Engineering (Data Science)

[GitHub Profile](https://github.com/sattarbaigp-oss)

---

*Developed as part of the AccioJob India AI Open Round 2 analytical case challenge.*
