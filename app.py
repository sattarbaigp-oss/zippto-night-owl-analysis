"""Zippto Night Owl — interactive analysis of cleaned, delivered orders.

The notebook is the source of cleaned data, cost calculations and experiment
inference. Operational views recompute metrics; statistical views retain the
complete assigned population. The app never sends customer data to an API.
"""

from pathlib import Path
import json
import re
import math

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(page_title="Zippto Night Owl | Analytics",
                   page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")

DATA = Path(__file__).resolve().parent / "dashboard_data"
START = pd.Timestamp("2026-08-03")
LAUNCH = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-22")
BANDS = ["Day", "Night"]
COLORS = {"Day": "#59B5DD", "Night": "#B2A0F2",
          "control": "#59B5DD", "free_delivery": "#43C7A1"}
REPO = "https://github.com/sattarbaigp-oss/zippto-night-owl-analysis"

st.markdown("""
<style>
.block-container {max-width: 1500px; padding-top: 2.7rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {
    background: #162133; border: 1px solid #2B3950;
    border-radius: 10px; padding: 15px 17px; min-height: 102px;
}
[data-testid="stMetricValue"] {font-size: clamp(1.24rem, 2vw, 1.7rem);}
[data-testid="stMetricValue"] > div {white-space: normal; overflow: visible; text-overflow: clip;}
[data-testid="stMetricLabel"] {color:#C8D4E5;}
[data-testid="stSidebar"] {border-right:1px solid #29374d;}
h1 {letter-spacing: -0.035em; margin-bottom: 0.25rem;}
h2, h3 {letter-spacing: -0.018em;}
</style>
""", unsafe_allow_html=True)


# Data and formatting

@st.cache_data(show_spinner=False)
def load_data():
    data = pd.read_parquet(DATA / "orders.parquet")
    data["order_date"] = pd.to_datetime(data["order_date"]).dt.normalize()
    return data


@st.cache_data(show_spinner=False)
def load_report(filename):
    return pd.read_csv(DATA / filename)


def optional_report(filename):
    path = DATA / filename
    return load_report(filename) if path.is_file() else None


def exact_inr(value):
    if not math.isfinite(float(value)):
        return "N/A"
    whole, decimal = f"{abs(value):.2f}".split(".")
    if len(whole) > 3:
        tail, prefix = whole[-3:], whole[:-3]
        parts = []
        while prefix:
            parts.insert(0, prefix[-2:])
            prefix = prefix[:-2]
        whole = ",".join(parts + [tail])
    return ("-" if value < 0 else "") + f"₹{whole}.{decimal}"


def compact_inr(value):
    if not math.isfinite(float(value)):
        return "N/A"
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1e7:
        return f"{sign}₹{value / 1e7:.2f} Cr"
    if value >= 1e5:
        return f"{sign}₹{value / 1e5:.2f} L"
    return sign + exact_inr(value)


def safe_div(a, b):
    return a / b if b else np.nan


def pct(value):
    return f"{value:.2f}%" if pd.notna(value) else "N/A"


def repeat_rate(data):
    counts = data.groupby("customer_id").size()
    return (counts.ge(2).mean() * 100) if len(counts) else np.nan


def scope_label(city, bands, weeks, groups):
    first = START + pd.Timedelta(weeks=int(weeks[0])-1)
    last = START + pd.Timedelta(weeks=int(weeks[1])) - pd.Timedelta(days=1)
    return (f"{', '.join(city) or 'No cities'} | "
            f"{', '.join(bands) or 'No hour bands'} | "
            f"Weeks {weeks[0]}–{weeks[1]} ({first:%d %b}–{last:%d %b %Y}, IST) | "
            f"{', '.join(g.replace('_', ' ') for g in groups) or 'No groups'}")


def chart_style(fig, ytitle=None, xtitle=None, height=340, money_y=False):
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", color="#D6E1EF", size=12),
        title=dict(font=dict(size=16), x=0.02),
        margin=dict(l=16, r=16, t=62, b=48),
        legend=dict(title_text="", orientation="h", y=1.08, x=0),
        hoverlabel=dict(bgcolor="#223047", font_color="#F2F6FC"),
    )
    fig.update_xaxes(showgrid=False, title_text=xtitle, automargin=True)
    fig.update_yaxes(gridcolor="#29374D", title_text=ytitle, automargin=True)
    if money_y:
        fig.update_yaxes(tickprefix="₹", tickformat=",.0f")
    return fig


def show_chart(fig, key, ytitle=None, xtitle=None, **style):
    st.plotly_chart(chart_style(fig, ytitle, xtitle, **style),
                    use_container_width=True, key=key,
                    config={"displaylogo": False,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def show_table(frame, key=None):
    st.dataframe(frame, use_container_width=True, hide_index=True, key=key)


def save_csv(frame, name, key):
    st.download_button("Download summary CSV", frame.to_csv(index=False).encode(),
                       file_name=name, mime="text/csv", key=key)


# Required files keep the original repository structure.
try:
    df = load_data()
    store_calendar = load_report("store_nights.csv").copy()
except (FileNotFoundError, ValueError, ImportError) as exc:
    st.error(f"Could not load dashboard_data: {exc}")
    st.stop()

required = {"customer_id", "store_id", "city", "order_date", "hour", "hour_band",
            "week", "experiment_group", "gmv", "net_gmv", "discount",
            "refund_amount", "delivery_fee", "on_time", "net_revenue",
            "rider_cost", "packaging_cost", "store_cost", "contribution_margin"}
if missing := required - set(df.columns):
    st.error(f"Missing order fields: {', '.join(sorted(missing))}")
    st.stop()

store_calendar["order_date"] = pd.to_datetime(store_calendar["order_date"])
store_calendar["week"] = (store_calendar["order_date"] - START).dt.days // 7 + 1
store_calendar["hour_band"] = "Night"
all_cities = sorted(df["city"].dropna().unique().tolist())
all_groups = sorted(df["experiment_group"].dropna().unique().tolist())
min_week, max_week = int(df["week"].min()), int(df["week"].max())


# Filters and cost reconciliation

def filter_orders(cities, bands, weeks, groups):
    return df.loc[
        df["city"].isin(cities) & df["hour_band"].isin(bands)
        & df["week"].between(*weeks) & df["experiment_group"].isin(groups)
    ].copy()


def filter_idle(cities, bands, weeks, groups):
    # A shared cost on an empty store-night cannot be attributed to an arm.
    if "Night" not in bands or set(groups) != set(all_groups):
        return store_calendar.iloc[0:0].copy()
    return store_calendar.loc[
        store_calendar["city"].isin(cities)
        & store_calendar["week"].between(*weeks)
        & store_calendar["unallocated_cost"].gt(0)
    ].copy()


def metrics(orders, idle):
    count = len(orders)
    gross = orders["gmv"].sum()
    total_margin = (orders["contribution_margin"].sum()
                    - idle["unallocated_cost"].sum())
    night = orders.loc[orders["hour_band"].eq("Night")]
    return {
        "orders": count, "gross_gmv": gross,
        "net_gmv": orders["net_gmv"].sum(),
        "aov": safe_div(gross, count),
        "total_margin": total_margin,
        "margin_per_order": safe_div(total_margin, count),
        "repeat": repeat_rate(orders),
        "night_repeat": repeat_rate(night),
        "on_time": orders["on_time"].mean() * 100,
        "refund_rate": safe_div(orders["refund_amount"].sum(), gross) * 100,
        "night_share": safe_div(len(night), count) * 100,
        "customers": orders["customer_id"].nunique(),
    }


def economics(orders, idle, keys):
    """Outer join ensures idle costs remain even for a city/week with no orders."""
    result = (
        orders.groupby(keys, observed=True)
        .agg(orders=("gmv", "size"), gross_gmv=("gmv", "sum"),
             net_gmv=("net_gmv", "sum"), discounts=("discount", "sum"),
             refunds=("refund_amount", "sum"), revenue=("net_revenue", "sum"),
             rider=("rider_cost", "sum"), packaging=("packaging_cost", "sum"),
             allocated_store=("store_cost", "sum"),
             contribution=("contribution_margin", "sum"),
             on_time_orders=("on_time", "sum"))
        .reset_index()
    )
    extra = idle.groupby(keys, observed=True)["unallocated_cost"].sum().reset_index()
    result = result.merge(extra, on=keys, how="outer")
    numeric = [c for c in result.columns if c not in keys]
    result[numeric] = result[numeric].fillna(0)
    result["orders"] = result["orders"].astype(int)
    result["store_cost"] = result["allocated_store"] + result["unallocated_cost"]
    result["contribution"] -= result["unallocated_cost"]
    denominator = result["orders"].replace(0, np.nan)
    result["aov"] = result["gross_gmv"] / denominator
    result["margin_per_order"] = result["contribution"] / denominator
    result["on_time_pct"] = 100 * result["on_time_orders"] / denominator
    return result


def reset_filters():
    st.session_state["city_filter"] = all_cities
    st.session_state["band_filter"] = BANDS
    st.session_state["week_filter"] = (9, max_week)
    st.session_state["group_filter"] = all_groups


with st.sidebar:
    st.header("Filters")
    st.button("Reset to launch period", on_click=reset_filters, use_container_width=True, key="reset_filters")
    cities = st.multiselect("City", all_cities, default=all_cities, key="city_filter")
    bands = st.multiselect("Hour band", BANDS, default=BANDS, key="band_filter")
    weeks = st.slider("Dataset week", min_week, max_week, (9, max_week), key="week_filter")
    groups = st.multiselect("Experiment group", all_groups, default=all_groups,
                            format_func=lambda x: x.replace("_", " ").title(),
                            key="group_filter")
    st.divider()
    st.caption("Night: 00:00–03:59 IST; launch: 28 Sep 2026. Weeks 1–8 are pre-launch.")
    st.caption("Operational views follow filters. Experiment, validated SQL and forecast use the full study.")
    st.markdown(f"[Notebook & project report]({REPO})")

filtered = filter_orders(cities, bands, weeks, groups)
idle = filter_idle(cities, bands, weeks, groups)
scope = scope_label(cities, bands, weeks, groups)
kpi = metrics(filtered, idle)


# Header and headline metrics

st.title("Zippto Night Owl")
st.caption("Night delivery performance and profitability")
st.markdown("**Selected scope:** " + scope)

if filtered.empty:
    st.warning("No delivered orders match these filters. Full-study experiment and SQL results remain available.")

if "Night" in bands and set(groups) != set(all_groups):
    st.caption("Group-filtered contribution includes allocated store costs but excludes any shared, unallocated idle cost.")

c1, c2, c3 = st.columns(3)
c1.metric("Delivered orders", f"{kpi['orders']:,}")
c2.metric("Gross GMV", compact_inr(kpi["gross_gmv"]),
          help="Exact gross GMV: " + exact_inr(kpi["gross_gmv"]) + ". Before refunds.")
c3.metric("Average order value", exact_inr(kpi["aov"]))
c4, c5, c6 = st.columns(3)
c4.metric("Contribution / order", exact_inr(kpi["margin_per_order"]),
          help="Net revenue less rider, packaging and eligible store costs, divided by delivered orders.")
c5.metric("Repeat rate", pct(kpi["repeat"]),
          help="Customers with 2 or more orders / customers with at least one order in this selection.")
c6.metric("On-time delivery", pct(kpi["on_time"]),
          help="Delivered minutes at or below promised minutes.")
st.caption(f"Gross GMV (exact): {exact_inr(kpi['gross_gmv'])}  ·  "
           f"Net GMV after refunds: {exact_inr(kpi['net_gmv'])}")

overview, unit_tab, customer_tab, ab_tab, drill_tab, bonus_tab, ask_tab = st.tabs([
    "Overview", "Unit economics", "Customers", "A/B experiment",
    "Store drill-down", "Forecast & habit", "Ask the data"
])


# Operational overview

with overview:
    st.subheader("Day and night performance")
    by_band = economics(filtered, idle, ["hour_band"])
    if len(by_band):
        comparison = by_band.set_index("hour_band")
        cols = st.columns(2)
        for col, band in zip(cols, BANDS):
            with col:
                if band in comparison.index:
                    row = comparison.loc[band]
                    st.metric(f"{band} contribution / order", exact_inr(row["margin_per_order"]),
                              help=f"Total contribution: {exact_inr(row['contribution'])}")
                    st.caption(f"{int(row['orders']):,} orders · total contribution {compact_inr(row['contribution'])}")
                else:
                    st.metric(f"{band} contribution / order", "N/A")
                    st.caption("No orders or applicable idle costs in this selection.")
        if "Night" in comparison.index:
            night_row = comparison.loc["Night"]
            if night_row["contribution"] < 0:
                st.warning(f"Night operations lose {compact_inr(abs(night_row['contribution']))} "
                           f"in the selected scope. Combined day/night results can hide this loss.")
            elif night_row["contribution"] > 0:
                st.success("Night contribution is positive in this selection; confirm the full operating-cost context.")
        weekly = economics(filtered, idle, ["week", "hour_band"]).sort_values("week")
        left, right = st.columns(2)
        with left:
            fig = px.line(weekly, x="week", y="orders", color="hour_band",
                          markers=True, color_discrete_map=COLORS, title="Weekly orders")
            fig.update_xaxes(dtick=1)
            show_chart(fig, "weekly_orders", "Orders", "Dataset week")
        with right:
            fig = px.line(weekly, x="week", y="margin_per_order", color="hour_band",
                          markers=True, color_discrete_map=COLORS,
                          title="Weekly contribution per order")
            fig.add_hline(y=0, line_dash="dash", line_color="#AAB7CA")
            fig.update_xaxes(dtick=1)
            show_chart(fig, "weekly_margin", "INR per order", "Dataset week", money_y=True)
        left, right = st.columns(2)
        with left:
            city_net = filtered.groupby("city", as_index=False)["net_gmv"].sum().sort_values("net_gmv")
            if not city_net.empty:
                city_net["display"] = city_net["net_gmv"].map(compact_inr)
                fig = px.bar(city_net, x="net_gmv", y="city", orientation="h", text="display",
                             title="Net GMV by city", color_discrete_sequence=[COLORS["Day"]])
                fig.update_traces(textposition="auto",
                                  hovertemplate="%{y}<br>Net GMV ₹%{x:,.2f}<extra></extra>")
                fig.update_xaxes(tickprefix="₹")
                show_chart(fig, "city_net", xtitle="Net GMV (INR)")
        with right:
            if kpi["orders"]:
                fig = px.pie(by_band.loc[by_band["orders"].gt(0)], names="hour_band", values="orders",
                             hole=.62, color="hour_band", color_discrete_map=COLORS,
                             title="Order share by hour band")
                fig.update_traces(textposition="inside", textinfo="percent+label")
                show_chart(fig, "band_share")
        display_cols = ["hour_band", "orders", "gross_gmv", "net_gmv", "aov",
                        "contribution", "margin_per_order", "on_time_pct"]
        show_table(by_band[display_cols].round(2).rename(columns={
            "hour_band":"Hour band", "orders":"Orders", "gross_gmv":"Gross GMV (₹)",
            "net_gmv":"Net GMV (₹)", "aov":"AOV (₹)",
            "contribution":"Contribution (₹)", "margin_per_order":"CM/order (₹)",
            "on_time_pct":"On-time (%)"}), "band_summary")
        save_csv(by_band, "zippto_hour_band_summary.csv", "download_overview")
    else:
        st.info("Choose filters that include orders or applicable night-store costs.")


# Unit economics

with unit_tab:
    st.subheader("Revenue and operating costs")
    econ = economics(filtered, idle, ["city", "hour_band"])
    if not econ.empty:
        fig = px.bar(econ, x="city", y="margin_per_order", color="hour_band",
                     barmode="group", color_discrete_map=COLORS,
                     title="Contribution per order by city")
        fig.add_hline(y=0, line_dash="dash", line_color="#AAB7CA")
        show_chart(fig, "city_margin", "INR per order", "City", money_y=True)
        night_city = econ.loc[econ["hour_band"].eq("Night") & econ["orders"].gt(0)]
        if not night_city.empty:
            worst = night_city.loc[night_city["margin_per_order"].idxmin()]
            st.caption(f"Lowest night contribution per order in the current selection: "
                       f"{worst['city']} ({exact_inr(worst['margin_per_order'])}).")
        revenue = filtered["net_revenue"].sum()
        rider = filtered["rider_cost"].sum()
        packaging = filtered["packaging_cost"].sum()
        store = filtered["store_cost"].sum() + idle["unallocated_cost"].sum()
        waterfall = go.Figure(go.Waterfall(
            measure=["absolute", "relative", "relative", "relative", "total"],
            x=["Net revenue", "Riders", "Packaging", "Stores", "Contribution"],
            y=[revenue, -rider, -packaging, -store, 0],
            text=[compact_inr(x) for x in [revenue, -rider, -packaging, -store, kpi["total_margin"]]],
            textposition="outside",
            increasing={"marker":{"color":"#43C7A1"}},
            decreasing={"marker":{"color":"#F17E83"}},
            totals={"marker":{"color":"#B2A0F2"}},
        ))
        waterfall.update_layout(title="Revenue to contribution")
        show_chart(waterfall, "waterfall", "INR", height=380, money_y=True)
        m1, m2 = st.columns(2)
        m1.metric("Total contribution", compact_inr(kpi["total_margin"]),
                  help=exact_inr(kpi["total_margin"]))
        m2.metric("Night store cost", compact_inr(store), help=exact_inr(store))
        fields = ["city","hour_band","orders","gross_gmv","discounts","refunds","revenue",
                  "rider","packaging","allocated_store","unallocated_cost","store_cost",
                  "contribution","margin_per_order"]
        show_table(econ[fields].round(2), "city_econ")
        save_csv(econ, "zippto_unit_economics.csv", "download_econ")
    else:
        st.info("No matching orders or eligible idle store costs.")
    with st.expander("How contribution is calculated"):
        st.markdown("Net revenue = 22% × (GMV − discount) + delivery fee. Contribution = "
                    "net revenue − rider cost − ₹7 packaging − night store cost. The complete "
                    "store-night calendar includes ₹2,300 for each enabled store-night. "
                    "The supplied revenue formula does not explicitly deduct refunds; "
                    "refunds are deducted in net GMV and reported separately.")
        full_store_cost = store_calendar["fixed_cost"].sum()
        allocated_cost = (store_calendar["fixed_cost"] - store_calendar["unallocated_cost"]).sum()
        st.write(f"Full launch calendar: {len(store_calendar):,} store-nights; "
                 f"{int(store_calendar['night_order_count'].eq(0).sum())} with zero orders. "
                 f"Fixed cost {exact_inr(full_store_cost)}, allocated {exact_inr(allocated_cost)}, "
                 f"idle {exact_inr(store_calendar['unallocated_cost'].sum())}.")


# Customer and fulfilment metrics

with customer_tab:
    st.subheader("Customer engagement and fulfilment")
    c1, c2, c3 = st.columns(3)
    c1.metric("Unique customers", f"{kpi['customers']:,}")
    c2.metric("Night repeat rate", pct(kpi["night_repeat"]))
    c3.metric("Refunded GMV rate", pct(kpi["refund_rate"]))
    if not filtered.empty:
        counts = filtered.groupby("customer_id").size()
        labels = ["1", "2", "3–5", "6–10", "11+"]
        frequency = pd.cut(counts, bins=[0,1,2,5,10,np.inf], labels=labels)
        freq = frequency.value_counts(sort=False).reindex(labels, fill_value=0)
        freq = freq.rename_axis("orders_per_customer").reset_index(name="customers")
        service = filtered.groupby("hour_band", observed=True).agg(
            orders=("gmv","size"), gmv=("gmv","sum"), refunds=("refund_amount","sum"),
            on_time=("on_time","mean")).reset_index()
        service["on_time_pct"] = service["on_time"]*100
        service["refund_pct"] = 100*service["refunds"]/service["gmv"].replace(0,np.nan)
        left, right = st.columns(2)
        with left:
            fig = px.bar(freq, x="orders_per_customer", y="customers",
                         color_discrete_sequence=[COLORS["Night"]], title="Customer order frequency")
            show_chart(fig, "customer_frequency", "Customers", "Orders per customer")
        with right:
            fig = px.bar(service, x="hour_band", y="on_time_pct", color="hour_band",
                         color_discrete_map=COLORS, title="On-time delivery rate")
            fig.update_yaxes(range=[0,100], ticksuffix="%")
            show_chart(fig, "service_rate", "On-time (%)", "Hour band")
        show_table(service[["hour_band","orders","on_time_pct","refund_pct"]].round(2),
                   "service_table")
    else:
        st.info("No customer orders in this selection.")
    st.caption("Repeat rate is descriptive: it does not prove that night delivery caused a habit.")


# Full-study A/B experiment

with ab_tab:
    st.subheader("Free delivery versus control")
    st.caption("Full eight-week randomised experiment; sidebar filters do not alter these statistics.")
    summary = load_report("experiment_summary.csv")
    tests = load_report("statistical_results.csv")
    weekly_exp = load_report("weekly_experiment_effects.csv")
    indexed = summary.set_index("experiment_group")
    control, treated = indexed.loc["control"], indexed.loc["free_delivery"]
    lift = (treated["night_orders_per_user"]/control["night_orders_per_user"]-1)*100
    var_effect = treated["variable_margin_per_user"]-control["variable_margin_per_user"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Assigned customers", f"{int(summary['assigned_users'].sum()):,}")
    c2.metric("Night frequency lift", f"{lift:+.2f}%")
    c3.metric("Variable CM effect / user", exact_inr(var_effect))
    st.markdown("**Business interpretation:** The waiver increased order frequency but reduced "
                "variable contribution. The experiment measures the fee-waiver policy, not "
                "the impact of launching night delivery itself.")
    comparison = pd.DataFrame([
        ["Assigned users", control["assigned_users"], treated["assigned_users"]],
        ["Conversion (%)", control["conversion_pct"], treated["conversion_pct"]],
        ["Night orders / assigned user", control["night_orders_per_user"], treated["night_orders_per_user"]],
        ["Night AOV (₹)", control["night_aov"], treated["night_aov"]],
        ["Night CM / order (₹)", control["night_margin_per_order"], treated["night_margin_per_order"]],
        ["Variable CM / user (₹)", control["variable_margin_per_user"], treated["variable_margin_per_user"]],
    ], columns=["Metric","Control","Free delivery"])
    show_table(comparison.round(4), "experiment_scorecard")
    left, right = st.columns(2)
    with left:
        fig = px.line(weekly_exp, x="week", y="lift_pct", markers=True,
                      color_discrete_sequence=[COLORS["Night"]], title="Weekly frequency lift")
        fig.add_hline(y=0, line_dash="dash")
        fig.update_yaxes(ticksuffix="%")
        fig.update_xaxes(dtick=1)
        show_chart(fig, "weekly_lift", "Lift (%)", "Week since launch")
    with right:
        fig = go.Figure(go.Scatter(
            x=weekly_exp["week"], y=weekly_exp["absolute_effect"],
            mode="lines+markers", line={"color":"#B2A0F2"},
            error_y={"type":"data", "symmetric":False,
                     "array":weekly_exp["ci_upper"]-weekly_exp["absolute_effect"],
                     "arrayminus":weekly_exp["absolute_effect"]-weekly_exp["ci_lower"]},
            name="Treatment effect"))
        fig.update_layout(title="Weekly effect and 95% CI")
        fig.add_hline(y=0, line_dash="dash")
        fig.update_xaxes(dtick=1)
        show_chart(fig, "weekly_ci", "Incremental orders/user", "Week since launch")
    st.caption(f"Observed lift: {weekly_exp.iloc[0]['lift_pct']:.2f}% in week 1 "
               f"to {weekly_exp.iloc[-1]['lift_pct']:.2f}% in week 8. "
               "This pattern is consistent with a fading promotional effect.")
    st.subheader("Statistical evidence")
    # Keep tiny p-values readable instead of rounding them all to zero.
    formatted = tests.copy()
    for name in ["p_value", "holm_adjusted_p"]:
        if name in formatted:
            formatted[name] = formatted[name].map(
                lambda x: "<1e-300" if x == 0 else f"{x:.3g}")
    show_table(formatted, "statistical_tests")
    save_csv(tests, "zippto_experiment_statistics.csv", "download_statistics")
    with st.expander("Assignment, balance and treatment checks", expanded=True):
        assignment = optional_report("assignment_balance.csv")
        if assignment is not None:
            show_table(assignment.round(4), "assignment_balance")
        show_table(load_report("randomisation_balance.csv").round(5), "randomisation_balance")
        fees = optional_report("treatment_implementation.csv")
        if fees is not None:
            show_table(fees.round(4), "fee_implementation")
        st.caption("The original notebook tests sample ratio mismatch and baseline city, tenure, "
                   "order and GMV balance. This view includes all assigned users, including zero purchasers.")
    with st.expander("Novelty and financial impact", expanded=True):
        st.write("Early versus late treatment effect")
        show_table(load_report("novelty_test.csv"), "novelty_test")
        st.write("Estimated incremental financial impact")
        show_table(load_report("incremental_financial_impact.csv").round(2), "impact_table")


# City → store → week → hour drill-down

with drill_tab:
    st.subheader("Explore operational performance")
    available_cities = sorted(set(filtered["city"]) | set(idle["city"]))
    if available_cities:
        dcity = st.selectbox("City to explore", available_cities, key="drill_city")
        subset = filtered.loc[filtered["city"].eq(dcity)]
        d_idle = idle.loc[idle["city"].eq(dcity)]
        available_stores = sorted(set(subset["store_id"]) | set(d_idle["store_id"]))
        dstore = st.selectbox("Store", ["All stores"]+available_stores, key="drill_store")
        if dstore != "All stores":
            subset = subset.loc[subset["store_id"].eq(dstore)]
            d_idle = d_idle.loc[d_idle["store_id"].eq(dstore)]
        available_weeks = sorted(set(subset["week"]) | set(d_idle["week"]))
        dweek = st.selectbox("Week", ["All selected weeks"]+available_weeks, key="drill_week")
        if dweek != "All selected weeks":
            subset = subset.loc[subset["week"].eq(dweek)]
            d_idle = d_idle.loc[d_idle["week"].eq(dweek)]
        dmetrics = metrics(subset,d_idle)
        c1, c2, c3 = st.columns(3)
        c1.metric("Delivered orders", f"{dmetrics['orders']:,}")
        c2.metric("Gross GMV", compact_inr(dmetrics["gross_gmv"]), help=exact_inr(dmetrics["gross_gmv"]))
        c3.metric("Contribution / order", exact_inr(dmetrics["margin_per_order"]))
        if len(subset):
            hourly = subset.groupby("hour").agg(
                orders=("gmv","size"), gmv=("gmv","sum"),
                allocated_margin=("contribution_margin","sum"),
                on_time=("on_time","mean")).reset_index()
            hourly["on_time_pct"] = hourly.pop("on_time")*100
            fig = px.bar(hourly, x="hour", y="orders", title=f"Hourly demand | {dcity}",
                         color_discrete_sequence=[COLORS["Day"]])
            fig.update_xaxes(dtick=1, range=[-.5,23.5])
            show_chart(fig, "hourly_drill", "Orders", "Hour (IST)")
            show_table(hourly.round(2), "hourly_table")
            save_csv(hourly, "zippto_store_hourly_summary.csv", "download_drill")
        st.caption(f"Total contribution: {exact_inr(dmetrics['total_margin'])}; "
                   f"idle store cost: {exact_inr(d_idle['unallocated_cost'].sum())}. "
                   "Hourly rows include allocated order-level margin; idle costs are not distributed to individual hours.")
    else:
        st.info("No matching cities to drill into.")
    st.subheader("Data quality audit (all 16 weeks)")
    show_table(load_report("data_quality_report.csv"), "quality_audit")


# Bonus analyses from the notebook. They use the entire study, not filters.

with bonus_tab:
    st.subheader("Four-week night demand forecast")
    st.caption("Full study, forecast from 23 Nov to 20 Dec 2026. Delivered orders proxy fulfilled demand.")
    daily_forecast = optional_report("daily_forecast.csv")
    weekly_forecast = optional_report("weekly_forecast.csv")
    validation = optional_report("forecast_validation.csv")
    if daily_forecast is not None and weekly_forecast is not None and validation is not None:
        forecast = daily_forecast.copy()
        forecast["date"] = pd.to_datetime(forecast["date"])
        dates = pd.date_range(LAUNCH, END)
        history = df.loc[df["hour_band"].eq("Night") & df["order_date"].ge(LAUNCH)]
        history = history.groupby("order_date").size().reindex(dates, fill_value=0)
        model = validation.sort_values("MAE").iloc[0]
        c1,c2,c3=st.columns(3)
        c1.metric("Forecast night orders", f"{round(forecast['forecast_orders'].sum()):,}")
        c2.metric("Selected model", model["model"])
        c3.metric("Holdout MAE", f"{model['MAE']:.2f} orders/day")
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=history.index, y=history.values, name="Actual",
                                 mode="lines", line={"color":COLORS["Day"]}))
        fig.add_trace(go.Scatter(x=forecast["date"], y=forecast["forecast_orders"],
                                 mode="lines", name="Forecast",
                                 line={"color":COLORS["Night"],"dash":"dash"}))
        fig.update_layout(title="Night demand • actual and projected")
        show_chart(fig,"forecast","Orders/day","Date",height=385)
        left,right=st.columns(2)
        with left:
            st.write("Forecast by week")
            show_table(weekly_forecast,"weekly_forecast_table")
        with right:
            st.write("Chronological holdout comparison")
            show_table(validation.round(3),"forecast_validation")
        save_csv(forecast,"zippto_daily_forecast.csv","download_forecast")
        st.caption("42 training days and 14 holdout days; selected by MAE. "
                   "Weekly totals are rounded independently. No prediction intervals were estimated. "
                   "This is not a forecast under a different fee policy.")
    else:
        st.info("Upload daily_forecast.csv, weekly_forecast.csv and forecast_validation.csv "
                "to dashboard_data to display the validated bonus forecast.")
    st.divider()
    st.subheader("Does daytime engagement improve?")
    habit = optional_report("customer_habit_summary.csv")
    spillover = optional_report("daytime_spillover.csv")
    if habit is not None and spillover is not None:
        long = habit.melt(id_vars="segment",
                          value_vars=["pre_day_orders_per_user","post_day_orders_per_user"],
                          var_name="period", value_name="day_orders_per_user")
        long["period"] = long["period"].map({"pre_day_orders_per_user":"Pre-launch",
                                            "post_day_orders_per_user":"Post-launch"})
        fig=px.bar(long,x="segment",y="day_orders_per_user",color="period",
                   barmode="group",title="Daytime frequency by observed night usage",
                   color_discrete_sequence=[COLORS["Day"],COLORS["Night"]])
        show_chart(fig,"habit","Day orders/customer","Segment")
        show_table(habit.round(4),"habit_table")
        st.write("Randomised daytime spillover")
        show_table(spillover.round(6),"spillover_table")
        st.caption("The user segments are self-selected and descriptive. "
                   "The randomised fee-waiver comparison is a separate test; "
                   "the observed daytime effect is not statistically significant.")
    else:
        st.info("Upload customer_habit_summary.csv and daytime_spillover.csv "
                "to dashboard_data to display the validated habit analysis.")


# Business question retrieval, plus scoped calculations from the live filters.

STOP_WORDS = set("the a an what is are was were how many much of in on for to by from "
                 "show me please give tell data does do did and during which has have had".split())

def normal(text):
    return re.sub(r"[^a-z0-9]+"," ",str(text).lower()).strip()


def tokens(text):
    return {{"duplicates": "duplicate", "timestamps": "timestamp"}.get(word, word)
            for word in normal(text).split()} - STOP_WORDS


QA_ALIASES = {
    1:"total delivered orders after cleaning all 16 weeks",
    2:"rank cities by net gmv city ranking highest sales",
    3:"what percentage share of orders are night orders since launch",
    4:"night day average order value aov basket size",
    5:"night day on time delivery service performance",
    6:"night day contribution margin profitability margin per order",
    7:"city worst most negative lowest night margin loss",
    8:"night repeat rate retention customers ordered at least twice",
    9:"night day refund rate refunded gmv",
    10:"how many duplicate rows removed",
    11:"how many raw utc timestamps timezone rows",
    12:"experiment treatment free delivery control orders per assigned user lift",
}


def format_answer(row):
    try:
        result = json.loads(row["answer"])
        return pd.DataFrame(result)
    except (ValueError, TypeError):
        return pd.DataFrame({"Answer":[str(row["answer"])]})


def find_saved_question(question, qa):
    q = normal(question)
    qt = tokens(q)
    if not qt:
        return None
    # exact match gets priority; otherwise require meaningful term overlap.
    for _, row in qa.iterrows():
        if q == normal(row["business_question"]):
            return row
        if q == f"q{int(row['question_number'])}":
            return row
    ranked = []
    for _, row in qa.iterrows():
        candidate = tokens(str(row["business_question"])+" "+
                           QA_ALIASES.get(int(row["question_number"]),""))
        match = qt & candidate
        score = len(match)/max(len(qt),1)
        if len(match) >= 2 and score >= .65:
            ranked.append((score, len(match), row))
    ranked.sort(key=lambda item:(item[0],item[1]),reverse=True)
    if not ranked or (len(ranked)>1 and ranked[0][:2]==ranked[1][:2]):
        return None
    return ranked[0][2]


def live_question(question):
    """Accept explicit metric questions for the exact current filter scope."""
    q = normal(question)
    # Scope is selected with sidebar controls, never guessed from the message.
    if any(re.search(r"\b"+re.escape(normal(c))+r"\b",q) for c in all_cities) or re.search(
        r"\b(night|day|control|free delivery|week|launch|city|cities|store|compare|versus|vs|hourly|most|lowest|highest|all time)\b",q):
        return ("Use the sidebar to select city, hour band, week and experiment group; then ask a metric "
                "such as 'What is gross GMV?' For fixed comparisons use the validated SQL mode.")
    specs = [
        (r"\b(net gmv|gmv after refunds)\b", "Net GMV", "net_gmv", exact_inr,
         "Sum of GMV less linked refund amounts."),
        (r"\b(gross gmv|gmv)\b", "Gross GMV", "gross_gmv", exact_inr, "Sum of GMV before refunds."),
        (r"\b(aov|average order value|basket size)\b", "Average order value", "aov", exact_inr, "Gross GMV / delivered orders."),
        (r"\b(margin per order|contribution per order|contribution margin per order)\b", "Contribution per order",
         "margin_per_order", exact_inr, "Allocated order contribution less eligible idle cost / orders."),
        (r"\b(total contribution|total margin)\b", "Total contribution", "total_margin", exact_inr,
         "Order contribution less eligible idle costs."),
        (r"\b(repeat rate|repeat customers)\b", "Repeat rate", "repeat", pct,
         "Customers with 2+ orders / customers with 1+ orders."),
        (r"\b(on time|delivery performance)\b", "On-time delivery", "on_time", pct,
         "Delivered within promised minutes / delivered orders."),
        (r"\b(refund rate|refunded gmv rate)\b", "Refunded GMV rate", "refund_rate", pct,
         "Refund value / gross GMV."),
        (r"\b(unique customers|number of customers|customer count)\b", "Unique customers", "customers",
         lambda v:f"{v:,}", "Distinct purchasing customers."),
        (r"\b(order count|delivered orders|number of orders|total orders|how many orders)\b", "Delivered orders",
         "orders", lambda v:f"{v:,}", "Count of cleaned delivered orders."),
    ]
    matched = [item for item in specs if re.search(item[0],q)]
    # 'Net GMV' also matches generic GMV; prefer the specific metric.
    if any(i[2]=="net_gmv" for i in matched):
        matched = [i for i in matched if i[2]!="gross_gmv"]
    if len(matched)!=1:
        return "I can calculate one supported metric at a time. Try the examples, or use a validated SQL question."
    _, label, key, fmt, definition = matched[0]
    return f"**{label}: {fmt(kpi[key])}**\n\n{definition}\n\nScope: {scope}."


with ask_tab:
    st.subheader("Ask the data")
    st.caption("A rule-based assistant: calculated filtered metrics and retrieval of the 12 verified SQL answers. "
               "It does not invent numbers or run arbitrary SQL.")
    qa = load_report("business_answers.csv")
    qa.columns = qa.columns.str.strip().str.lower().str.replace(" ","_",regex=False)
    mode = st.radio("Answer source", ["Current filters", "Validated SQL (original questions)"],
                    horizontal=True,key="answer_mode")
    if mode == "Current filters":
        st.caption("Change the sidebar first to set the scope. Examples: What is gross GMV? "
                   "What is margin per order? What is refund rate?")
        history_key="chat_live"
        if history_key not in st.session_state:
            st.session_state[history_key]=[]
        if st.button("Clear chat",key="clear_live"):
            st.session_state[history_key]=[]
        with st.form("live_question_form",clear_on_submit=True):
            question=st.text_input("Ask about a metric",placeholder="What is gross GMV?")
            submitted=st.form_submit_button("Ask")
        if submitted and question.strip():
            response=live_question(question)
            st.session_state[history_key].append((question,response))
            st.session_state[history_key]=st.session_state[history_key][-8:]
        for question,response in st.session_state[history_key]:
            with st.chat_message("user"):
                st.write(question)
            with st.chat_message("assistant"):
                st.markdown(response)
        st.caption("Previous messages retain their original filter scope.")
    else:
        if not {"question_number","business_question","answer","sql_query"}.issubset(qa.columns):
            st.error("The business answers file has unexpected column names.")
        else:
            options = ["Type a question"]+qa["business_question"].tolist()
            example=st.selectbox("Verified business question",options,key="qa_example")
            question=st.text_input("Or ask in your own words",key="qa_custom",
                                   placeholder="Which city has the worst night margin?")
            # Selecting a question is an explicit retrieval, not a fuzzy guess.
            if st.button("Show verified answer",key="qa_run"):
                row = (find_saved_question(question,qa) if question.strip()
                       else (qa.loc[qa["business_question"].eq(example)].iloc[0]
                             if example!="Type a question" else None))
                if row is None:
                    st.session_state.pop("last_saved_answer",None)
                    st.warning("No reliable match. Choose an original business question or use Q1–Q12.")
                else:
                    st.session_state["last_saved_answer"]=int(row["question_number"])
            if "last_saved_answer" in st.session_state:
                row=qa.loc[qa["question_number"].eq(st.session_state["last_saved_answer"])].iloc[0]
                with st.chat_message("assistant"):
                    st.markdown(f"**Q{int(row['question_number'])}. {row['business_question']}**")
                    show_table(format_answer(row),"qa_answer")
                    with st.expander("Supporting SQL query",expanded=True):
                        st.code(row["sql_query"],language="sql")
                    st.caption("Original study scope from the validated notebook; not affected by sidebar filters.")
            with st.expander("All 12 original questions"):
                show_table(qa[["question_number","business_question"]],"question_catalogue")

st.divider()
st.caption("Sattar Baig · AccioJob India AI Open 2026 · Data analytics case study")
st.markdown(f"[Project repository and report]({REPO})")
