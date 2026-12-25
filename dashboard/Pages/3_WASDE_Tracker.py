import streamlit as st
import pandas as pd

st.set_page_config(page_title="WASDE Tracker", layout="wide")

st.title("USDA WASDE Tracker")
st.caption("Corn supply and demand balance sheet, tracked across successive WASDE releases")

wasde = pd.read_csv("data/wasde_tracker.csv", parse_dates=["release_date"])
wasde = wasde.sort_values("release_date")

# ---------------------------------------------------------------
# Marketing year filter - a report can contain rows for two different
# marketing years at once (old crop + new crop), so let the user pick
# which one(s) to look at rather than plotting them on top of each other
# by default.
# ---------------------------------------------------------------
available_years = sorted(wasde["marketing_year"].unique())
selected_years = st.multiselect(
    "Marketing year(s)", available_years, default=available_years
)

filtered = wasde[wasde["marketing_year"].isin(selected_years)]

st.header("Full History")
st.dataframe(filtered, use_container_width=True)

# ---------------------------------------------------------------
# Ending Stocks trend - the single most-watched number on the balance
# sheet, since its direction (not just its level) drives most of the
# market's read on whether the supply picture is tightening or loosening.
# ---------------------------------------------------------------
st.header("Ending Stocks Trend")

if not filtered.empty:
    chart_data = filtered.pivot_table(
        index="release_date", columns="marketing_year", values="ending_stocks_bb"
    )
    st.line_chart(chart_data)
else:
    st.info("No data for the selected marketing year(s).")

st.markdown("""
**What this tells a trader:** tracking ending stocks across successive WASDE reports
shows whether USDA's supply/demand outlook is tightening or loosening over time.
A falling trend generally supports higher prices; a rising trend generally pressures
prices lower. A single report matters less than the direction of the trend, and
comparing old-crop vs. new-crop lines side by side shows whether tightness is a
right-now problem, a next-year problem, or both.
""")

# ---------------------------------------------------------------
# Production trend - the main driver of ending stocks changes
# month-to-month, since acreage and yield revisions flow straight
# through to the supply side of the balance sheet.
# ---------------------------------------------------------------
st.header("Production Trend")

if not filtered.empty:
    prod_chart = filtered.pivot_table(
        index="release_date", columns="marketing_year", values="production_bb"
    )
    st.line_chart(prod_chart)

st.markdown("""
**What this tells a trader:** production revisions are usually the biggest driver
of ending stocks changes from one report to the next. A production cut that isn't
matched by a demand cut of similar size flows straight through to tighter ending
stocks, and vice versa.
""")

# ---------------------------------------------------------------
# Demand-side breakdown - exports, feed use, ethanol use side by side,
# so a trader can see which demand category is actually moving rather
# than just watching one aggregate number.
# ---------------------------------------------------------------
st.header("Demand-Side Breakdown (Most Recent Report per Marketing Year)")

if not filtered.empty:
    most_recent = filtered.sort_values("release_date").groupby("marketing_year").tail(1)
    demand_cols = most_recent.set_index("marketing_year")[["feed_use_bb", "exports_bb", "ethanol_use_bb"]]
    st.bar_chart(demand_cols.T)

st.markdown("""
**What this tells a trader:** the balance sheet's demand side isn't one number,
it's three separate markets (livestock feeders, export buyers, ethanol plants)
that don't always move together. A stocks change driven by exports says something
different about the market than the same change driven by feed use.
""")