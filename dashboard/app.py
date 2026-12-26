import streamlit as st
import pandas as pd
import json
import yfinance as yf
from datetime import date, datetime

st.set_page_config(page_title="Corn Market Briefing System", layout="wide")

st.title("🌽 Corn Market Briefing System")
st.caption("Daily corn futures briefing for grain merchandisers")

# ---------------------------------------------------------------
# LIVE QUOTE
# Fetched fresh on every load (cached 60s so we don't hammer Yahoo).
# This uses fast_info, which reflects the true last-traded price -
# the same number you'd see on Yahoo's site - instead of relying on
# a daily OHLC bar that is still "in progress" until market close.
# ---------------------------------------------------------------
@st.cache_data(ttl=60)
def get_live_quote():
    ticker = yf.Ticker("ZC=F")
    info = ticker.fast_info
    return {
        "last_price": info["last_price"] / 100,  # cents to dollars
        "previous_close": info["previous_close"] / 100,  # cents to dollars
        "day_high": info["day_high"] / 100,  # cents to dollars
        "day_low": info["day_low"] / 100,  # cents to dollars
        "last_volume": info["last_volume"],
        "fetched_at": datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
    }

# Load the processed data with indicators (historical, refreshed once/day
# via the pipeline scripts - moving averages don't need to be live)
data = pd.read_csv("data/processed/corn_futures_indicators.csv",
                    index_col="Date", parse_dates=True)

# CBOT corn is quoted in cents per bushel (518.75 = $5.1875).
# Convert the price columns to dollars so every "$" on screen is correct.
price_columns = ["Open", "High", "Low", "Close", "MA_20", "MA_50", "MA_100"]
data[price_columns] = data[price_columns] / 100

# Historical row - last COMPLETED session, used for MAs/volatility only
latest = data.iloc[-1]
previous = data.iloc[-2]

st.header("Current Corn Futures")

top_col1, top_col2 = st.columns([4, 1])
with top_col2:
    if st.button("🔄 Refresh price"):
        get_live_quote.clear()
        st.rerun()

try:
    quote = get_live_quote()
    # Use the official prior-session close from our own pipeline data as the
    # reference point for % change, rather than yfinance's fast_info
    # previous_close - for near-24hr futures, fast_info's session boundary
    # doesn't always line up with Yahoo's displayed settlement-based previous
    # close, which threw the % off even though the live price itself was correct.
    prior_close = latest["Close"]
    live_change = quote["last_price"] - prior_close
    live_change_pct = (live_change / prior_close) * 100

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        label="Live Price",
        value=f"${quote['last_price']:.4f}",
        delta=f"{live_change_pct:.2f}%"
    )

    col2.metric(
        label="Day High / Low ($/bu)",
        value=f"{quote['day_high']:.4f} / {quote['day_low']:.4f}"
    )

    col3.metric(
        label="20-Day MA",
        value=f"${latest['MA_20']:.4f}"
    )

    col4.metric(
        label="50-Day MA",
        value=f"${latest['MA_50']:.4f}"
    )

    st.caption(f"Live price as of {quote['fetched_at']} · refreshes automatically every 60s")

except Exception as e:
    st.warning("Couldn't fetch a live quote right now, showing last recorded session instead.")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        label="Close Price (last session)",
        value=f"${latest['Close']:.4f}",
        delta=f"{latest['Daily_Return']:.2f}%"
    )
    col2.metric(label="Volume", value=f"{int(latest['Volume']):,}")
    col3.metric(label="20-Day MA", value=f"${latest['MA_20']:.4f}")
    col4.metric(label="50-Day MA", value=f"${latest['MA_50']:.4f}")

st.metric(
    label="100-Day MA",
    value=f"${latest['MA_100']:.4f}"
) 
st.header("Price Charts")

st.image("figures/price_moving_averages.png")
st.markdown("""
**What this tells a trader:** the relationship between price and its moving averages
signals trend direction and momentum. Price trading above a rising 50-day average
generally reflects an uptrend; a break below it can signal weakening momentum.
""")

st.image("figures/volume.png")
st.markdown("""
**What this tells a trader:** volume shows whether a price move has real conviction
behind it. A sharp price move on unusually low volume
is a signal to be cautious rather than assume the move will continue.
""")
st.info("📊 The full USDA WASDE Tracker, including historical trend charts, has moved to its own page. Use the sidebar to open **WASDE Tracker**.")
st.header("Market Summary")

with open("reports/market_summary.md", "r") as f:
    summary_content = f.read()
st.markdown(summary_content)

st.header("Market Journal")

# Load journal entries
with open("data/journal_entries.json", "r") as f:
    entries = json.load(f)

# Show only the most recent entry
if entries:
    latest = entries[-1]
    st.subheader(f"📅 {latest['date']}")
    close = float(latest['close_price'])
    close = close / 100 if close > 100 else close  # older entries were typed in cents
    st.write(f"**Close Price:** ${close:.4f} | **Change:** {latest['change']}")
    st.write(f"**My guess before checking news:** {latest['guess']}")
    st.write(f"**What actually happened:** {latest['actual']}")
    st.write(f"**Bullish factors:** {latest['bullish']}")
    st.write(f"**Bearish factors:** {latest['bearish']}")
    st.write(f"**My opinion:** {latest['opinion']}")
    if "predicted_direction" in latest:
        st.write(f"**Call for next session:** {latest['predicted_direction']}")
    st.write(f"**Confidence:** {latest['confidence']}/10")
else:
    st.info("No journal entries yet.")

st.divider()

# Form to add a new entry
with st.expander("➕ Add Today's Entry"):
    with st.form("new_entry_form"):
        entry_date = st.date_input("Date", value=date.today())
        close_price = st.text_input("Close Price ($/bu, for example 4.4575)")
        change = st.text_input("Change (%)")
        guess = st.text_area("My guess before checking news")
        actual = st.text_area("What actually happened")
        bullish = st.text_area("Bullish factors")
        bearish = st.text_area("Bearish factors")
        opinion = st.text_area("My opinion - where does this go next?")
        predicted_direction = st.selectbox(
            "Structured call for NEXT session (used to track your accuracy over time)",
            ["Up", "Down", "Flat"]
        )
        confidence = st.slider("Confidence", 1, 10, 5)

        submitted = st.form_submit_button("Save Entry")

        if submitted:
            new_entry = {
                "date": str(entry_date),
                "close_price": close_price,
                "change": change,
                "guess": guess,
                "actual": actual,
                "bullish": bullish,
                "bearish": bearish,
                "opinion": opinion,
                "predicted_direction": predicted_direction,
                "confidence": str(confidence)
            }
            entries.append(new_entry)
            with open("data/journal_entries.json", "w") as f:
                json.dump(entries, f, indent=2)
            st.success("Entry saved! Refresh to see it as the latest entry.")