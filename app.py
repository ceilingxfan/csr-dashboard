import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="CSR Team Dashboard", layout="wide")

# ---------------------------------------------------------
#  SECTION 1: PREVIOUS MONTH RESULTS (STATIC / HARD-CODED)
# ---------------------------------------------------------

PREV_MONTH = {
    "revenue": 37424.82,
    "outbound_calls": 914,
    "outbound_booked": 263,
    "memberships": 9,
    "booking_pct": 92.50,
    "avg_call_time": "3:29",
}

PREV_GOALS = {
    "outbound_calls": 700,
    "outbound_booked": 215,
    "memberships": 30,
    "booking_pct": 90,
    "avg_call_time": "3:00",
}

# ---------------------------------------------------------
#  SECTION 2: CURRENT TEAM GOALS
# ---------------------------------------------------------

TEAM_GOALS = {
    "outbound_calls": 720,
    "outbound_booked": 275,
    "memberships": 15,
    "booking_pct": 90,
    "avg_call_time": "3:00",
}

# ---------------------------------------------------------
#  SECTION 3: INDIVIDUAL GOALS
# ---------------------------------------------------------

CSR_GOALS = {
    "Megan A.": {
        "outbound_calls": 360,
        "outbound_booked": 160,
        "memberships": 9,
        "booking_pct": 93,
        "avg_call_time": "3:00",
    },
    "Caren": {
        "outbound_calls": 360,
        "outbound_booked": 115,
        "memberships": 6,
        "booking_pct": 90,
        "avg_call_time": "3:00",
    },
}

# ---------------------------------------------------------
#  UI START
# ---------------------------------------------------------

st.title("CSR Team Dashboard")

# ---------------------------------------------------------
#  SECTION 1 — PREVIOUS MONTH PERFORMANCE
# ---------------------------------------------------------

st.header("Previous Month Team Performance")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Revenue Booked", f"${PREV_MONTH['revenue']:,.2f}")

with col2:
    hit = PREV_MONTH["outbound_calls"] >= PREV_GOALS["outbound_calls"]
    st.metric(
        f"Outbound Calls {'✅' if hit else '❌'}",
        f"{PREV_MONTH['outbound_calls']} / {PREV_GOALS['outbound_calls']}"
    )

with col3:
    hit = PREV_MONTH["outbound_booked"] >= PREV_GOALS["outbound_booked"]
    st.metric(
        f"Outbound Booked {'✅' if hit else '❌'}",
        f"{PREV_MONTH['outbound_booked']} / {PREV_GOALS['outbound_booked']}"
    )

col4, col5, col6 = st.columns(3)

with col4:
    hit = PREV_MONTH["memberships"] >= PREV_GOALS["memberships"]
    st.metric(
        f"Memberships Sold {'✅' if hit else '❌'}",
        f"{PREV_MONTH['memberships']} / {PREV_GOALS['memberships']}"
    )

with col5:
    hit = PREV_MONTH["booking_pct"] >= PREV_GOALS["booking_pct"]
    st.metric(
        f"Booking % {'✅' if hit else '❌'}",
        f"{PREV_MONTH['booking_pct']}% / {PREV_GOALS['booking_pct']}%"
    )

with col6:
    hit = PREV_MONTH["avg_call_time"] <= PREV_GOALS["avg_call_time"]
    st.metric(
        f"Avg Call Time {'✅' if hit else '❌'}",
        f"{PREV_MONTH['avg_call_time']} / {PREV_GOALS['avg_call_time']}"
    )

st.markdown("---")

# ---------------------------------------------------------
#  SECTION 2 — CURRENT TEAM GOALS
# ---------------------------------------------------------

st.header("Current Team Goals")

g1, g2, g3, g4, g5 = st.columns(5)
g1.metric("Outbound Calls", TEAM_GOALS["outbound_calls"])
g2.metric("Outbound Booked", TEAM_GOALS["outbound_booked"])
g3.metric("Memberships Sold", TEAM_GOALS["memberships"])
g4.metric("Booking %", f"{TEAM_GOALS['booking_pct']}%")
g5.metric("Avg Call Time", TEAM_GOALS["avg_call_time"])

st.markdown("---")

# ---------------------------------------------------------
#  SECTION 3 — INDIVIDUAL CSR SCORECARDS
# ---------------------------------------------------------

st.header("Individual CSR Scorecards")

uploaded = st.file_uploader("Upload current month CSR CSV", type=["csv"])

if uploaded:
    df = pd.read_csv(uploaded)

    c1, c2 = st.columns(2)

    # Helper to get CSR rows
    def get_rows(name):
        return df[df["Name"].str.contains(name.split()[0], case=False, na=False)]

    # Universal time parser
    def parse_time_to_seconds(x):
        if pd.isna(x):
            return np.nan

        s = str(x).strip()

        # Case 1: decimal minutes (e.g., 21.1818181)
        if s.replace(".", "", 1).isdigit():
            return float(s) * 60

        # Case 2: time with colons (mm:ss or hh:mm:ss)
        if ":" in s:
            parts = s.split(":")
            parts = [float(p) for p in parts]

            if len(parts) == 3:  # hh:mm:ss
                h, m, sec = parts
            elif len(parts) == 2:  # mm:ss
                h = 0
                m, sec = parts
            else:
                return np.nan

            return h * 3600 + m * 60 + sec

        return np.nan

    # Format seconds → mm:ss
    def format_time(seconds):
        if pd.isna(seconds):
            return "N/A"
        m = int(seconds // 60)
        s = int(seconds % 60)
        return f"{m}:{s:02d}"

    # -------------------------
    # Megan
    # -------------------------
    with c1:
        st.subheader("Megan A.")
        rows = get_rows("Megan")
        if rows.empty:
            st.write("No data found for Megan.")
        else:
            r = rows

            outbound_calls = int(r["Outbound Calls"].sum())
            outbound_booked = int(r["Outbound Calls Booked"].sum())
            memberships = int(r["Customer Memberships Sold"].sum())

            # Correct booking % source
            raw = str(r["Inbound Booking Rate"].iloc[0]).strip().replace("%", "")
            booking_pct = float(raw)

            avg_time_sec = r["Average Inbound Call Time"].apply(parse_time_to_seconds).mean()

            st.write(f"**Outbound Calls:** {outbound_calls} / {CSR_GOALS['Megan A.']['outbound_calls']}")
            st.write(f"**Outbound Booked:** {outbound_booked} / {CSR_GOALS['Megan A.']['outbound_booked']}")
            st.write(f"**Memberships Sold:** {memberships} / {CSR_GOALS['Megan A.']['memberships']}")
            st.write(f"**Booking %:** {booking_pct:.2f}% / {CSR_GOALS['Megan A.']['booking_pct']}%")
            st.write(f"**Avg Call Time:** {format_time(avg_time_sec)} / {CSR_GOALS['Megan A.']['avg_call_time']}")

    # -------------------------
    # Caren
    # -------------------------
    with c2:
        st.subheader("Caren")
        rows = get_rows("Caren")
        if rows.empty:
            st.write("No data found for Caren.")
        else:
            r = rows

            outbound_calls = int(r["Outbound Calls"].sum())
            outbound_booked = int(r["Outbound Calls Booked"].sum())
            memberships = int(r["Customer Memberships Sold"].sum())

            # Correct booking % source
            raw = str(r["Inbound Booking Rate"].iloc[0]).strip().replace("%", "")
            booking_pct = float(raw)

            avg_time_sec = r["Average Inbound Call Time"].apply(parse_time_to_seconds).mean()

            st.write(f"**Outbound Calls:** {outbound_calls} / {CSR_GOALS['Caren']['outbound_calls']}")
            st.write(f"**Outbound Booked:** {outbound_booked} / {CSR_GOALS['Caren']['outbound_booked']}")
            st.write(f"**Memberships Sold:** {memberships} / {CSR_GOALS['Caren']['memberships']}")
            st.write(f"**Booking %:** {booking_pct:.2f}% / {CSR_GOALS['Caren']['booking_pct']}%")
            st.write(f"**Avg Call Time:** {format_time(avg_time_sec)} / {CSR_GOALS['Caren']['avg_call_time']}")

else:
    st.info("Upload the current month's CSR CSV to populate individual scorecards.")