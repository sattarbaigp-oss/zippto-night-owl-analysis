# 🌙 Zippto Night Owl — Business Intelligence & Experiment Analysis

**AccioJob India AI Open | Round 2 | Data Analyst (Gen AI)**

Developed by **Sattar Baig**

## 🚀 Live Project

- [Interactive Streamlit Dashboard](https://zippto-night-owl-sattar.streamlit.app/)
- [Complete Analysis Notebook](notebooks/Zippto_Night_Owl_Analysis.ipynb)
- [CFO Decision Memo](reports/CFO_Memo.md)
- [Responsible AI Judgment](reports/AI_Judgment.md)
- [Final Professional Report](reports/Zippto_Night_Owl_Final_Report.pdf)

## Business Problem

Zippto, a 10-minute grocery delivery platform, introduced midnight-to-4 AM delivery across four cities. A randomised free-delivery experiment was conducted to evaluate customer adoption and profitability.

The objective is to determine whether night delivery creates sustainable business value or generates operational losses that outweigh customer engagement benefits.

## Project Objectives

- Clean and validate transactional data.
- Evaluate daytime and night-time unit economics.
- Answer 12 business questions using reproducible SQL.
- Measure the causal impact of free delivery.
- Investigate customer retention and promotional novelty.
- Develop an interactive business intelligence dashboard.
- Forecast four weeks of future night demand.
- Provide an evidence-based CFO recommendation.

## Key Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Duplicate rows removed | 3,702 |
| Raw UTC timestamp rows | 102,224 |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Night average order value | ₹475.08 |
| Night contribution margin per order | −₹21.52 |
| Day contribution margin per order | ₹97.17 |
| Night repeat rate | 85.72% |
| Night on-time delivery rate | 80.31% |
| Free-delivery frequency lift | +14.85% |

Order-level contribution metrics should be interpreted alongside unallocated store-night operating costs.

## Analytical Deliverables

| Module | Deliverable |
|---|---|
| M1 | Data quality audit and timezone correction |
| M2 | Unit economics and store-night profitability |
| M3 | Twelve business questions with SQL queries |
| M4 | Randomised experiment and statistical analysis |
| M5 | Interactive Streamlit dashboard |
| M6 | CFO decision memo |
| M7 | Responsible AI usage and analytical judgment |

## Bonus Analysis

- Customer habit formation and daytime spillover analysis.
- Four-week night demand forecasting with chronological validation.
- Natural-language question matching assistant with validated answers and supporting SQL.

## Dashboard Features

- Executive KPI overview
- City and weekly performance analysis
- Unit economics and cost breakdown
- Customer behaviour analysis
- A/B experiment results
- Operational drill-down
- Ask-the-Data assistant

Interactive filters support city, hour band, week and experiment group.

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

    zippto-night-owl-analysis/
    ├── .streamlit/
    │   └── config.toml
    ├── dashboard_data/
    ├── notebooks/
    │   └── Zippto_Night_Owl_Analysis.ipynb
    ├── reports/
    │   ├── CFO_Memo.md
    │   └── AI_Judgment.md
    ├── app.py
    ├── requirements.txt
    └── README.md

## Run the Dashboard Locally

Clone the repository:

    git clone https://github.com/sattarbaigp-oss/zippto-night-owl-analysis.git

Navigate to the project directory:

    cd zippto-night-owl-analysis

Install dependencies:

    pip install -r requirements.txt

Launch the application:

    streamlit run app.py

## Business Recommendation

Continue night delivery selectively, discontinue blanket free-delivery subsidies and optimise store-level operating costs before expanding.

Customer engagement is promising, but promotional demand must translate into sustainable incremental contribution.

## Responsible AI Usage

Generative AI assisted with coding, debugging, analytical methods and documentation. Outputs were validated against the supplied dataset using reproducible calculations, statistical tests and manual checks.

The Ask-the-Data feature retrieves previously calculated answers rather than generating unsupported numerical results.

## Author

**Sattar Baig**

B.Tech — Computer Science and Engineering (Data Science)

[GitHub Profile](https://github.com/sattarbaigp-oss)

---

*Developed as part of the AccioJob India AI Open Round 2 analytical case challenge.*
