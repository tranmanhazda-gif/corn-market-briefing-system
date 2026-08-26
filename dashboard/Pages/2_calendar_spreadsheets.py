import streamlit as st
import yfinance as yf
from datetime import datetime

st.set_page_config(page_title="Calendar Spreads", layout="wide")
st.title("📊 Calendar Spreads")
st.caption("Compare futures contract months to read storage economics and market tightness")

st.markdown("""
A calendar spread is the price difference between two delivery months of the same
commodity — e.g. December corn vs. March corn. It tells you whether the market is
**paying you to store grain** (carry) or **paying a premium for grain right now**
(inverted), which is a read on how tight or loose the market really is, independent
of which way futures are trending.

**Spread = Nearby month price − Deferred month price**
""")

# Contract month codes: H=Mar, K=May, N=Jul, U=Sep, Z=Dec (standard corn delivery months)
# Dict order below IS chronological order - used to detect if the user picks
# a "nearby" month that's actually later than the "deferred" month.
CONTRACTS = {
    "Sep 2026 (ZCU26)": "ZCU26.CBT",
    "Dec 2026 (ZCZ26)": "ZCZ26.CBT",
    "Mar 2027 (ZCH27)": "ZCH27.CBT",
    "May 2027 (ZCK27)": "ZCK27.CBT",
    "Jul 2027 (ZCN27)": "ZCN27.CBT",
}
MONTH_ORDER = list(CONTRACTS.keys())

col1, col2 = st.columns(2)
with col1:
    nearby_label = st.selectbox("Nearby month", MONTH_ORDER, index=0)
with col2:
    deferred_label = st.selectbox("Deferred month", MONTH_ORDER, index=1)

nearby_ticker = CONTRACTS[nearby_label]
deferred_ticker = CONTRACTS[deferred_label]

if MONTH_ORDER.index(nearby_label) >= MONTH_ORDER.index(deferred_label):
    st.warning(
        f"⚠️ {nearby_label} isn't actually earlier than {deferred_label}. "
        f"Pick 'Nearby' as the sooner delivery month and 'Deferred' as the "
        f"later one, or the carry/inverted read below won't mean what it says."
    )


@st.cache_data(ttl=60)
def get_contract_price(ticker):
    """
    Fetches the latest price for a specific futures contract month via yfinance.
    Returns None on any failure (network issue, bad ticker, expired contract)
    so the page can fall back to manual entry instead of crashing.

    NOTE ON UNITS: Yahoo Finance quotes CBOT corn (.CBT tickers) in USX
    (cents per bushel), e.g. 491.25 means $4.9125/bu, NOT $491.25/bu.
    We divide by 100 here so every price used downstream is already in
    real dollars-per-bushel - manual entry (below) is also dollars, so
    both paths stay consistent.
    """
    try:
        info = yf.Ticker(ticker).fast_info
        price = info["last_price"]
        return float(price) / 100 if price else None
    except Exception:
        return None


if st.button("🔄 Refresh prices"):
    st.cache_data.clear()

nearby_price = get_contract_price(nearby_ticker)
deferred_price = get_contract_price(deferred_ticker)

manual_mode = nearby_price is None or deferred_price is None

if manual_mode:
    st.warning(
        "Live fetch didn't return both prices (this ticker format doesn't always "
        "resolve on Yahoo Finance, especially for deferred months). Enter them "
        "manually below — e.g. from barchart.com or your broker platform."
    )
    c1, c2 = st.columns(2)
    with c1:
        nearby_price = st.number_input(
            f"{nearby_label} price ($/bu)", min_value=0.0, value=0.0, step=0.0025, format="%.4f"
        )
    with c2:
        deferred_price = st.number_input(
            f"{deferred_label} price ($/bu)", min_value=0.0, value=0.0, step=0.0025, format="%.4f"
        )

st.divider()

if nearby_price and deferred_price:
    spread_dollars = nearby_price - deferred_price
    spread_cents = spread_dollars * 100

    m1, m2, m3 = st.columns(3)
    m1.metric(nearby_label, f"${nearby_price:.4f}")
    m2.metric(deferred_label, f"${deferred_price:.4f}")
    m3.metric("Spread (Nearby − Deferred)", f"{spread_cents:+.2f}¢")

    if spread_dollars < 0:
        st.success(
            f"**Carry market** — {deferred_label} trades {abs(spread_cents):.2f}¢ above "
            f"{nearby_label}. The market is paying to store grain: ample supply, no "
            f"urgency to move it now."
        )
    elif spread_dollars > 0:
        st.error(
            f"**Inverted market** — {nearby_label} trades {spread_cents:.2f}¢ above "
            f"{deferred_label}. The market is paying a premium for grain right now: "
            f"tight nearby supply or urgent demand."
        )
    else:
        st.info("**Flat spread** — nearby and deferred are priced the same.")

    st.markdown("""
    **What this tells a trader:** a full carry market rewards patience — storing grain
    and selling later captures the spread. An inverted market rewards moving grain now.
    Compare this against today's basis reading: if both point the same direction (e.g.
    narrow/positive basis *and* an inverted spread), that's a consistent signal of
    tightness at both the local and national level.
    """)
else:
    st.info("Enter both contract prices above to see the spread.")

st.caption(f"Last checked: {datetime.now().strftime('%Y-%m-%d %H:%M')} (local)")