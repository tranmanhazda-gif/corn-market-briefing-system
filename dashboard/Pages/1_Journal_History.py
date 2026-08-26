import streamlit as st
import json
import pandas as pd

st.set_page_config(page_title="Journal History", layout="wide")
st.title("📖 Journal History")

# Load all entries
with open("data/journal_entries.json", "r") as f:
    entries = json.load(f)

# Load price history to score each entry's "call for next session" against
# what actually happened on the next trading day.
price_data = pd.read_csv("data/processed/corn_futures_indicators.csv",
                          index_col="Date", parse_dates=True).sort_index()

FLAT_THRESHOLD = 0.1  # % move within this band counts as "Flat", not Up/Down

def score_entry(entry):
    """
    Compares this entry's predicted_direction against what corn futures
    actually did on the NEXT trading day after the entry was logged.
    Returns (actual_direction, actual_pct, result) or (None, None, "Pending"/"N/A").
    """
    if "predicted_direction" not in entry:
        return None, None, "N/A"  # older entries logged before this feature existed

    try:
        entry_date = pd.Timestamp(entry["date"])
        future_dates = price_data.index[price_data.index > entry_date]
        if len(future_dates) == 0:
            return None, None, "Pending"  # next session hasn't happened yet

        next_date = future_dates[0]
        entry_close = float(entry["close_price"])
        next_close = price_data.loc[next_date, "Close"]
        actual_pct = (next_close - entry_close) / entry_close * 100

        if actual_pct > FLAT_THRESHOLD:
            actual_direction = "Up"
        elif actual_pct < -FLAT_THRESHOLD:
            actual_direction = "Down"
        else:
            actual_direction = "Flat"

        result = "✅ Correct" if actual_direction == entry["predicted_direction"] else "❌ Missed"
        return actual_direction, actual_pct, result
    except (ValueError, KeyError):
        return None, None, "N/A"

scored_entries = []
for e in entries:
    actual_dir, actual_pct, result = score_entry(e)
    scored_entries.append({**e, "actual_direction": actual_dir,
                            "actual_pct": actual_pct, "result": result})

# --- Accuracy summary ---
graded = [e for e in scored_entries if e["result"] in ("✅ Correct", "❌ Missed")]
if graded:
    correct = sum(1 for e in graded if e["result"] == "✅ Correct")
    accuracy = correct / len(graded) * 100

    st.subheader("🎯 Prediction Accuracy")
    col1, col2, col3 = st.columns(3)
    col1.metric("Hit Rate", f"{accuracy:.0f}%")
    col2.metric("Correct Calls", f"{correct} / {len(graded)}")
    pending = sum(1 for e in scored_entries if e["result"] == "Pending")
    col3.metric("Pending (awaiting next session)", pending)
    st.caption("Scored by comparing your 'call for next session' against the next "
               "trading day's actual close. Moves within ±0.1% count as Flat.")
else:
    st.info("No scored predictions yet — add a 'call for next session' to new entries "
            "to start tracking your accuracy over time.")

st.divider()

# Search bar
search_term = st.text_input("🔍 Search entries (searches all fields)")

# Filter entries based on search term
if search_term:
    filtered = [
        e for e in scored_entries
        if search_term.lower() in json.dumps(e).lower()
    ]
else:
    filtered = scored_entries

# Sort by date, most recent first
filtered = sorted(filtered, key=lambda e: e["date"], reverse=True)

st.write(f"Showing {len(filtered)} of {len(entries)} entries")

# Display each entry as a clickable, collapsible section
for entry in filtered:
    label = f"📅 {entry['date']}  —  ${entry['close_price']} ({entry['change']})"
    if entry["result"] not in ("N/A",):
        label += f"  ·  {entry['result']}"
    with st.expander(label):
        st.write(f"**My guess before checking news:** {entry['guess']}")
        st.write(f"**What actually happened:** {entry['actual']}")
        st.write(f"**Bullish factors:** {entry['bullish']}")
        st.write(f"**Bearish factors:** {entry['bearish']}")
        st.write(f"**My opinion:** {entry['opinion']}")
        if "predicted_direction" in entry:
            st.write(f"**Call for next session:** {entry['predicted_direction']}")
        if entry["result"] == "Pending":
            st.write("**Outcome:** Next session hasn't happened yet")
        elif entry["actual_direction"] is not None:
            st.write(f"**Actual next session:** {entry['actual_direction']} "
                      f"({entry['actual_pct']:+.2f}%) — {entry['result']}")
        st.write(f"**Confidence:** {entry['confidence']}")