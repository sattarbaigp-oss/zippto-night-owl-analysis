
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

DATA = Path(__file__).parent / "dashboard_data"

COLORS = {
    "Day": "#38BDF8",
    "Night": "#A78BFA",
    "control": "#38BDF8",
    "free_delivery": "#34D399"
}

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    background-color: #162133;
    border: 1px solid #29374d;
    padding: 16px;
    border-radius: 12px;
}
[data-testid="stMetricValue"] {
    font-size: 1.65rem;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# LOAD DATA
# ==========================================

@st.cache_data
def load_data():
    df = pd.read_parquet(DATA / "orders.parquet")
    df["order_date"] = pd.to_datetime(df["order_date"])
    return df

@st.cache_data
def load_report(filename):
    return pd.read_csv(DATA / filename)

df = load_data()

idle = load_report("store_nights.csv")
idle["order_date"] = pd.to_datetime(idle["order_date"])

idle["week"] = (
    (idle["order_date"] - pd.Timestamp("2026-08-03"))
    .dt.days // 7
) + 1

# ==========================================
# SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🌙 Zippto Night Owl")
st.sidebar.caption("Business Intelligence Dashboard")

cities = sorted(df["city"].unique())
groups = sorted(df["experiment_group"].unique())

selected_cities = st.sidebar.multiselect(
    "City",
    cities,
    default=cities
)

selected_bands = st.sidebar.multiselect(
    "Hour band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

selected_weeks = st.sidebar.slider(
    "Week range",
    min_value=int(df["week"].min()),
    max_value=int(df["week"].max()),
    value=(9, 16)
)

selected_groups = st.sidebar.multiselect(
    "Experiment group",
    groups,
    default=groups
)

st.sidebar.divider()

st.sidebar.caption(
    "Weeks 1–8: Pre-launch | Weeks 9–16: Post-launch"
)

st.sidebar.info(
    "Night = 00:00–03:59 IST. "
    "Launch: 28 September 2026."
)

filtered = df[
    df["city"].isin(selected_cities)
    & df["hour_band"].isin(selected_bands)
    & df["week"].between(*selected_weeks)
    & df["experiment_group"].isin(selected_groups)
].copy()

# Include zero-order store-night costs.
# These costs cannot be directly assigned to
# individual experiment groups.

idle_filtered = idle[
    idle["city"].isin(selected_cities)
    & idle["week"].between(*selected_weeks)
].copy()

include_idle = (
    "Night" in selected_bands
    and set(selected_groups) == set(groups)
)

idle_cost = (
    idle_filtered["unallocated_cost"].sum()
    if include_idle else 0
)

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def money(value):
    return f"₹{value:,.2f}"

def safe_div(a, b):
    return a / b if b else np.nan

def repeat_rate(data):
    counts = data.groupby("customer_id").size()
    return (
        (counts >= 2).mean() * 100
        if len(counts) else np.nan
    )

def chart_style(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=50, b=20),
        legend_title_text=""
    )
    return fig

# ==========================================
# HEADER
# ==========================================

st.title("🌙 Zippto Night Owl")
st.caption(
    "Midnight Delivery • Unit Economics • "
    "Customer Behaviour • Experiment Analysis"
)

st.write(
    "A decision-support dashboard evaluating "
    "the demand and profitability of night delivery."
)

if filtered.empty:
    st.warning(
        "No orders match the selected filters."
    )
    st.stop()

if (
    not include_idle
    and "Night" in selected_bands
    and idle_filtered["unallocated_cost"].sum() > 0
):
    st.warning(
        "Group-filtered margins exclude shared "
        "zero-order store-night costs."
    )

# ==========================================
# MANDATORY KPI CARDS
# ==========================================

orders_count = len(filtered)
gmv = filtered["gmv"].sum()
aov = safe_div(gmv, orders_count)

total_margin = (
    filtered["contribution_margin"].sum()
    - idle_cost
)

margin_per_order = safe_div(
    total_margin, orders_count
)

repeat = repeat_rate(filtered)

on_time_pct = (
    filtered["on_time"].mean() * 100
)


# Format GMV using Indian currency units
def compact_inr(value):
    if abs(value) >= 10000000:
        return f"₹{value / 10000000:.2f} Cr"
    elif abs(value) >= 100000:
        return f"₹{value / 100000:.2f} L"
    else:
        return f"₹{value:,.2f}"


# Format exact amount using Indian comma grouping
def exact_inr(value):
    whole, decimal = f"{abs(value):.2f}".split(".")

    if len(whole) > 3:
        last_three = whole[-3:]
        remaining = whole[:-3]

        groups = []

        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        whole = ",".join(groups + [last_three])

    sign = "-" if value < 0 else ""

    return f"{sign}₹{whole}.{decimal}"


# First row: Business performance
c1, c2, c3 = st.columns(3)

c1.metric("Delivered Orders", f"{orders_count:,}")

with c2:
    st.metric("Gross GMV", compact_inr(gmv))
    st.caption(f"Exact value: {exact_inr(gmv)}")

c3.metric("Average Order Value", money(aov))

# Second row: Profitability and customer metrics
c4, c5, c6 = st.columns(3)

c4.metric("Margin per Order", money(margin_per_order))

c5.metric("Repeat Rate", f"{repeat:.2f}%")

c6.metric("On-time Delivery", f"{on_time_pct:.2f}%")

st.caption(
    "Repeat rate: customers with at least two "
    "orders within the selected filters, divided "
    "by customers with at least one order."
)

st.divider()

# ==========================================
# DASHBOARD TABS
# ==========================================

overview, economics, behaviour, experiment_tab, drilldown = st.tabs([
    "Executive Overview",
    "Unit Economics",
    "Customer Behaviour",
    "A/B Experiment",
    "Drill-down & Data"
])

# ==========================================
# TAB 1: EXECUTIVE OVERVIEW
# ==========================================

with overview:

    st.subheader("Business Performance")

    weekly = (
        filtered.groupby(["week", "hour_band"])
        .agg(
            orders=("gmv", "size"),
            gmv=("gmv", "sum"),
            margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    if include_idle:
        idle_week = (
            idle_filtered.groupby("week")
            ["unallocated_cost"].sum()
        )

        weekly["margin"] -= np.where(
            weekly["hour_band"].eq("Night"),
            weekly["week"].map(idle_week).fillna(0),
            0
        )

    weekly["margin_per_order"] = (
        weekly["margin"] / weekly["orders"]
    )

    c1, c2 = st.columns(2)

    with c1:
        fig = px.line(
            weekly,
            x="week",
            y="orders",
            color="hour_band",
            markers=True,
            color_discrete_map=COLORS,
            title="Weekly Order Volume"
        )
        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    with c2:
        fig = px.line(
            weekly,
            x="week",
            y="margin_per_order",
            color="hour_band",
            markers=True,
            color_discrete_map=COLORS,
            title="Weekly Contribution per Order"
        )
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    city_gmv = (
        filtered.groupby("city", as_index=False)
        ["net_gmv"].sum()
        .sort_values("net_gmv")
    )

    c3, c4 = st.columns(2)

    with c3:
        fig = px.bar(
            city_gmv,
            x="net_gmv",
            y="city",
            orientation="h",
            title="Net GMV by City",
            color_discrete_sequence=["#38BDF8"]
        )
        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    with c4:
        fig = px.pie(
            filtered.groupby("hour_band")
            .size().reset_index(name="orders"),
            names="hour_band",
            values="orders",
            hole=0.6,
            color="hour_band",
            color_discrete_map=COLORS,
            title="Day vs Night Order Share"
        )
        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

# ==========================================
# TAB 2: UNIT ECONOMICS
# ==========================================

with economics:

    st.subheader("Contribution Margin Analysis")

    econ = (
        filtered.groupby(["city", "hour_band"])
        .agg(
            orders=("gmv", "size"),
            gmv=("gmv", "sum"),
            discounts=("discount", "sum"),
            revenue=("net_revenue", "sum"),
            rider=("rider_cost", "sum"),
            packaging=("packaging_cost", "sum"),
            store=("store_cost", "sum"),
            margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    if include_idle:
        idle_city = (
            idle_filtered.groupby("city")
            ["unallocated_cost"].sum()
        )

        extra_cost = np.where(
            econ["hour_band"].eq("Night"),
            econ["city"].map(idle_city).fillna(0),
            0
        )

        econ["store"] += extra_cost
        econ["margin"] -= extra_cost

    econ["margin_per_order"] = (
        econ["margin"] / econ["orders"]
    )

    fig = px.bar(
        econ,
        x="city",
        y="margin_per_order",
        color="hour_band",
        barmode="group",
        color_discrete_map=COLORS,
        title="Contribution Margin per Order by City"
    )

    fig.add_hline(y=0, line_dash="dash")

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True
    )

    st.subheader("Revenue-to-Margin Waterfall")

    revenue = filtered["net_revenue"].sum()
    rider = filtered["rider_cost"].sum()
    packaging = filtered["packaging_cost"].sum()
    store = filtered["store_cost"].sum() + idle_cost

    fig = go.Figure(go.Waterfall(
        measure=[
            "absolute",
            "relative",
            "relative",
            "relative",
            "total"
        ],
        x=[
            "Net Revenue",
            "Rider Cost",
            "Packaging",
            "Store Cost",
            "Contribution"
        ],
        y=[
            revenue,
            -rider,
            -packaging,
            -store,
            0
        ],
        increasing={
            "marker": {"color": "#34D399"}
        },
        decreasing={
            "marker": {"color": "#F87171"}
        },
        totals={
            "marker": {"color": "#818CF8"}
        }
    ))

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True
    )

    st.dataframe(
        econ.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Margin uses the supplied cost-sheet formula. "
        "Fixed night store costs are allocated "
        "across orders at each store-night."
    )

# ==========================================
# TAB 3: CUSTOMER BEHAVIOUR
# ==========================================

with behaviour:

    st.subheader("Customer Engagement & Service")

    night = filtered[
        filtered["hour_band"] == "Night"
    ]

    night_repeat = repeat_rate(night)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Unique Customers",
        f"{filtered['customer_id'].nunique():,}"
    )

    c2.metric(
        "Night Repeat Rate",
        f"{night_repeat:.2f}%"
        if len(night) else "N/A"
    )

    c3.metric(
        "Refund Rate",
        f"{safe_div(filtered['refund_amount'].sum(), gmv)*100:.2f}%"
    )

    customer_counts = (
        filtered.groupby("customer_id")
        .size()
        .reset_index(name="orders")
    )

    customer_counts["frequency_band"] = pd.cut(
        customer_counts["orders"],
        bins=[0, 1, 2, 5, 10, np.inf],
        labels=["1", "2", "3–5", "6–10", "11+"]
    )

    freq = (
        customer_counts["frequency_band"]
        .value_counts(sort=False)
        .reset_index()
    )

    freq.columns = ["frequency_band", "customers"]

    c4, c5 = st.columns(2)

    with c4:
        fig = px.bar(
            freq,
            x="frequency_band",
            y="customers",
            title="Customer Order Frequency",
            color_discrete_sequence=["#A78BFA"]
        )

        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    service = (
        filtered.groupby("hour_band")
        .agg(
            on_time=("on_time", "mean"),
            refunds=("refund_amount", "sum"),
            gmv=("gmv", "sum")
        )
        .reset_index()
    )

    service["on_time_pct"] = service["on_time"] * 100

    service["refund_pct"] = (
        service["refunds"] / service["gmv"] * 100
    )

    with c5:
        fig = px.bar(
            service,
            x="hour_band",
            y="on_time_pct",
            color="hour_band",
            color_discrete_map=COLORS,
            title="On-time Delivery Rate (%)"
        )

        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    st.dataframe(
        service.round(2),
        use_container_width=True,
        hide_index=True
    )

# ==========================================
# TAB 4: EXPERIMENT ANALYSIS
# ==========================================

with experiment_tab:

    st.subheader("Free Delivery vs Control")

    st.info(
        "This section displays the full eight-week "
        "randomised experiment. Sidebar filters do "
        "not change these statistical results, "
        "because all assigned users must be retained."
    )

    summary = load_report("experiment_summary.csv")

    tests = load_report("statistical_results.csv")

    weekly_exp = load_report(
        "weekly_experiment_effects.csv"
    )

    control = summary[
        summary["experiment_group"] == "control"
    ].iloc[0]

    treatment = summary[
        summary["experiment_group"] == "free_delivery"
    ].iloc[0]

    lift = (
        treatment["night_orders_per_user"] /
        control["night_orders_per_user"] - 1
    ) * 100

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Assigned Users",
        f"{int(summary['assigned_users'].sum()):,}"
    )

    c2.metric(
        "Frequency Lift",
        f"{lift:+.2f}%"
    )

    c3.metric(
        "Variable Margin Effect / User",
        money(
            treatment["variable_margin_per_user"]
            - control["variable_margin_per_user"]
        )
    )

    fig = px.line(
        weekly_exp,
        x="week",
        y="lift_pct",
        markers=True,
        title="Weekly Frequency Lift (%)",
        color_discrete_sequence=["#A78BFA"]
    )

    fig.add_hline(y=0, line_dash="dash")

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=weekly_exp["week"],
        y=weekly_exp["absolute_effect"],
        mode="lines+markers",
        error_y=dict(
            type="data",
            symmetric=False,
            array=(
                weekly_exp["ci_upper"]
                - weekly_exp["absolute_effect"]
            ),
            arrayminus=(
                weekly_exp["absolute_effect"]
                - weekly_exp["ci_lower"]
            )
        ),
        name="Treatment Effect"
    ))

    fig.add_hline(y=0, line_dash="dash")

    fig.update_layout(
        title="Weekly Effect with 95% Confidence Intervals",
        xaxis_title="Week Since Launch",
        yaxis_title="Incremental Orders per User"
    )

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True
    )

    st.subheader("Statistical Results")

    st.dataframe(
        tests,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Randomisation Checks")

    st.dataframe(
        load_report("randomisation_balance.csv"),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Novelty Effect Test")

    st.dataframe(
        load_report("novelty_test.csv"),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Estimated Financial Impact")

    st.dataframe(
        load_report("incremental_financial_impact.csv"),
        use_container_width=True,
        hide_index=True
    )

# ==========================================
# TAB 5: INTERACTIVE DRILL-DOWN
# ==========================================

with drilldown:

    st.subheader("Explore Operational Performance")

    drill_city = st.selectbox(
        "Select a city",
        sorted(filtered["city"].unique())
    )

    city_data = filtered[
        filtered["city"] == drill_city
    ]

    drill_store = st.selectbox(
        "Select a store",
        ["All Stores"] +
        sorted(city_data["store_id"].unique().tolist())
    )

    if drill_store != "All Stores":
        city_data = city_data[
            city_data["store_id"] == drill_store
        ]

    drill_week = st.selectbox(
        "Select a week",
        ["All Weeks"] +
        sorted(city_data["week"].unique().tolist())
    )

    if drill_week != "All Weeks":
        city_data = city_data[
            city_data["week"] == drill_week
        ]

    drill_idle = idle_filtered[
        idle_filtered["city"] == drill_city
    ]

    if drill_store != "All Stores":
        drill_idle = drill_idle[
            drill_idle["store_id"] == drill_store
        ]

    if drill_week != "All Weeks":
        drill_idle = drill_idle[
            drill_idle["week"] == drill_week
        ]

    extra_idle = (
        drill_idle["unallocated_cost"].sum()
        if include_idle else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Orders", f"{len(city_data):,}")

    c2.metric(
        "GMV",
        money(city_data["gmv"].sum())
    )

    c3.metric(
        "Contribution",
        money(
            city_data["contribution_margin"].sum()
            - extra_idle
        )
    )

    hourly = (
        city_data.groupby("hour")
        .agg(
            orders=("gmv", "size"),
            gmv=("gmv", "sum"),
            margin=("contribution_margin", "sum"),
            on_time=("on_time", "mean")
        )
        .reset_index()
    )

    fig = px.bar(
        hourly,
        x="hour",
        y="orders",
        title=f"Hourly Order Demand — {drill_city}",
        color_discrete_sequence=["#38BDF8"]
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True
    )

    st.caption(
        "Hourly margin contains allocated order-level "
        "costs. Idle store-night costs are shown "
        "separately in the contribution KPI."
    )

    st.dataframe(
        hourly.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Drill-down Summary",
        data=hourly.to_csv(index=False),
        file_name="zippto_drilldown.csv",
        mime="text/csv"
    )

    st.subheader("Data Quality Audit")

    st.dataframe(
        load_report("data_quality_report.csv"),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# BONUS: ASK THE DATA
# ==========================================

import re
import json
from difflib import SequenceMatcher

st.divider()

st.subheader("💬 Ask Zippto Data")

st.caption(
    "Ask business questions and retrieve "
    "validated answers with supporting SQL."
)

qa_data = load_report("business_answers.csv")

qa_data.columns = (
    qa_data.columns.str.strip()
    .str.lower()
    .str.replace(" ", "_")
)

aliases = {
    1: "total delivered orders cleaned dataset",
    2: "net gmv city ranking highest sales",
    3: "night order share percentage",
    4: "average order value aov day night basket",
    5: "on time delivery service performance",
    6: "profitability contribution margin day night",
    7: "worst city night loss negative margin",
    8: "night customer repeat rate retention",
    9: "refund rate day night",
    10: "duplicate rows removed",
    11: "utc timestamps raw rows timezone",
    12: "experiment free delivery control frequency lift"
}

def tokenize(text):
    return set(re.findall(r"\w+", text.lower()))

def match_question(question):

    scores = []

    for _, row in qa_data.iterrows():

        qid = int(row["question_number"])

        candidate = (
            str(row["business_question"]) + " " +
            aliases.get(qid, "")
        )

        overlap = (
            len(tokenize(question) & tokenize(candidate))
            / max(len(tokenize(question)), 1)
        )

        similarity = SequenceMatcher(
            None,
            question.lower(),
            candidate.lower()
        ).ratio()

        scores.append(
            0.7 * overlap + 0.3 * similarity
        )

    if not scores:
        return None

    best = int(np.argmax(scores))

    if scores[best] < 0.35:
        return None

    return qa_data.iloc[best]

required_columns = {
    "question_number",
    "business_question",
    "answer",
    "sql_query"
}

if not required_columns.issubset(qa_data.columns):

    st.warning(
        "Question assistant: CSV column names "
        "need to be checked."
    )

else:

    example = st.selectbox(
        "Choose an example question",
        ["Type your own question"] +
        qa_data["business_question"].tolist()
    )

    question = st.text_input(
        "Ask a business question",
        value=(
            ""
            if example == "Type your own question"
            else example
        ),
        key="ask_" + example
    )

    if st.button("Ask the Data"):

        if not question.strip():

            st.warning("Please enter a question.")

        else:

            result = match_question(question)

            if result is None:

                st.warning(
                    "No confident match found. "
                    "Try one of the example questions."
                )

            else:

                st.markdown(
                    "**Matched business question**"
                )

                st.write(
                    result["business_question"]
                )

                st.markdown("**Validated answer**")

                try:

                    answer = json.loads(
                        result["answer"]
                    )

                    st.dataframe(
                        pd.DataFrame(answer),
                        hide_index=True
                    )

                except (ValueError, TypeError):

                    st.write(result["answer"])

                with st.expander(
                    "View supporting SQL query"
                ):

                    st.code(
                        result["sql_query"],
                        language="sql"
                    )

                st.caption(
                    "Source: validated notebook results. "
                    "Sidebar filters do not modify "
                    "these answers."
                )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Zippto Night Owl Analytics | "
    "Developed by Sattar Baig | "
    "AccioJob India AI Open — Round 2"
)

