import streamlit as st
import pandas as pd
import random
import time
import json
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from pathlib import Path

from pharmaiq.dashboard import auth

# simple authentication gate
if not auth.is_authenticated():
    auth.show_login()
    st.stop()
else:
    auth.show_logout()

st.set_page_config(layout="wide")

# Lightweight CSS to polish alignment and cards
st.markdown(
    """
    <style>
    .pharmaiq-header {font-family: monospace; text-align:center; font-size:20px; background:#f8fafc; padding:12px; border-radius:6px; margin-bottom:10px}
    .kpi-card {background: #ffffff; padding:12px; border-radius:8px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); text-align:center}
    .kpi-label {color:#6b7280; font-size:12px}
    .kpi-value {font-size:20px; font-weight:700}
    .section-panel {background:#ffffff; padding:10px; border-radius:6px; box-shadow:0 1px 4px rgba(0,0,0,0.04);}
    .mono-box {font-family: monospace; font-size:14px;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Header (centered, monospace)
st.markdown(
    "<div class='pharmaiq-header mono-box'>\n┌──────────────────────────────────────────────────────────┐<br>│&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;PharmaIQ Executive Control Center                 │<br>│&nbsp;&nbsp;&nbsp;&nbsp;Autonomous Health Retail Intelligence Platform           │<br>└──────────────────────────────────────────────────────────┘</div>",
    unsafe_allow_html=True,
)

# KPI row using small card-like HTML elements for consistent alignment
col_k1, col_k2, col_k3, col_k4 = st.columns(4)
with col_k1:
    st.markdown("<div class='kpi-card'><div class='kpi-label'>AI Confidence Score</div><div class='kpi-value'>87%</div><div class='kpi-label'>+3%</div></div>", unsafe_allow_html=True)
with col_k2:
    st.markdown("<div class='kpi-card'><div class='kpi-label'>Stores at Risk</div><div class='kpi-value'>4</div><div class='kpi-label'>-1</div></div>", unsafe_allow_html=True)
with col_k3:
    st.markdown("<div class='kpi-card'><div class='kpi-label'>Prevented Loss (est.)</div><div class='kpi-value'>$12.4k</div><div class='kpi-label'>+8%</div></div>", unsafe_allow_html=True)
with col_k4:
    st.markdown("<div class='kpi-card'><div class='kpi-label'>Forecast ROI</div><div class='kpi-value'>1.8x</div><div class='kpi-label'>+0.2x</div></div>", unsafe_allow_html=True)

st.write("")


# -------- STORE MAP DATA --------

# Accept either lat/lon or latitude/longitude column names and normalize to 'lat'/'lon'
store_data = pd.DataFrame({
    "store": ["Store 1", "Store 2", "Store 3", "Store 4"],
    "lat": [28.61, 28.63, 28.59, 28.67],
    "lon": [77.23, 77.21, 77.25, 77.20]
})

# If the data uses 'latitude'/'longitude', copy them to 'lat'/'lon'.
if "latitude" in store_data.columns and "longitude" in store_data.columns:
    store_data["lat"] = store_data["latitude"]
    store_data["lon"] = store_data["longitude"]
else:
    # Try a case-insensitive fallback for common column name variants
    cols = {c.lower(): c for c in store_data.columns}
    if "latitude" in cols and "longitude" in cols:
        store_data["lat"] = store_data[cols["latitude"]]
        store_data["lon"] = store_data[cols["longitude"]]
    else:
        if "lat" in cols and "lon" in cols:
            # already present as lat/lon (possibly mixed case)
            store_data["lat"] = store_data[cols["lat"]]
            store_data["lon"] = store_data[cols["lon"]]

# Optional reverse-geocoding: resolve lat/lon to human-friendly location names
def _reverse_geocode(lat, lon, user_agent="pharmaiq-dashboard/1.0"):
    base = "https://nominatim.openstreetmap.org/reverse"
    params = {"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 10, "addressdetails": 0}
    url = f"{base}?{urlencode(params)}"
    req = Request(url, headers={"User-Agent": user_agent})
    try:
        with urlopen(req, timeout=10) as resp:
            data = json.load(resp)
            return data.get("display_name") or data.get("name") or None
    except Exception:
        return None

# Load or initialize a small persistent cache to avoid repeated lookups across sessions
_cache_path = Path("data/reverse_cache.json")
if _cache_path.exists():
    try:
        _cache = json.loads(_cache_path.read_text())
    except Exception:
        _cache = {}
else:
    _cache = {}


# -------- TEMPERATURE DATA --------

temps = pd.DataFrame({
    "temperature":[random.uniform(2,10) for _ in range(20)]
})

# -------- EPIDEMIC DATA --------

disease_data = pd.DataFrame({
    "disease":["Dengue","Flu","COVID","Malaria"],
    "cases":[random.randint(10,200) for _ in range(4)]
})

# -------- LAYOUT (tabs) --------

# Build the requested layout using containers and columns
# First row: Store Risk Heatmap (left) + Cold Chain Intelligence Panel (right)
row1_col1, row1_col2 = st.columns([2, 3])

with row1_col1:
    st.markdown("""
    ┌─────────────────────┐
    │ Store Risk Heatmap  │
    └─────────────────────┘
    """)
    # Draw map/heatmap placeholder (use st.map for now)
    try:
        import pydeck as pdk
        df = store_data.dropna(subset=["lat", "lon"]).copy()
        df['coordinates'] = df.apply(lambda r: [r['lon'], r['lat']], axis=1)
        heat_layer = pdk.Layer('HeatmapLayer', data=df, get_position='coordinates')
        view = pdk.ViewState(latitude=df['lat'].mean(), longitude=df['lon'].mean(), zoom=6)
        st.pydeck_chart(pdk.Deck(layers=[heat_layer], initial_view_state=view))
    except Exception:
        st.map(store_data)

with row1_col2:
    st.markdown("""
    ┌─────────────────────────────────────┐
    │ Cold Chain Intelligence Panel       │
    └─────────────────────────────────────┘
    """)
    # Reuse the Altair chart for cold chain (with labels)
    temps_df = temps.reset_index().rename(columns={"index": "sample", 0: "temperature"})
    temps_df = temps_df.rename(columns={temps_df.columns[1]: "temperature"}) if temps_df.shape[1] > 1 else temps_df
    if "temperature" not in temps_df.columns:
        temps_df.columns = ["sample", "temperature"]
    try:
        import altair as alt
        chart = (
            alt.Chart(temps_df)
            .mark_line(point=True)
            .encode(
                x=alt.X("sample:O", title="Sample"),
                y=alt.Y("temperature:Q", title="Temperature (°C)"),
                tooltip=["sample", "temperature"],
            )
            .interactive()
        )
        st.altair_chart(chart, use_container_width=True)
    except Exception:
        st.line_chart(temps)

# Full-width Epidemic Demand Intelligence
st.markdown("""
┌───────────────────────────────────────────────────────────┐
│ Epidemic Demand Intelligence + Supply Chain Forecast      │
└───────────────────────────────────────────────────────────┘
""")
st.bar_chart(disease_data.set_index("disease"))

# Timeline
st.markdown("""
┌───────────────────────────────────────────────────────────┐
│ AI Decision Timeline (Planner → Critique → Action)        │
└───────────────────────────────────────────────────────────┘
""")
timeline = [
    "Event detected: Dengue outbreak",
    "PULSE agent forecast demand spike",
    "SOMA detected inventory shortage",
    "Planner recommended reorder",
    "Critique requested human approval",
    "Action executed: reorder placed",
]
for step in timeline:
    st.write("•", step)

# HUMAN APPROVAL

st.subheader("Decision Approval")

if st.button("Approve AI Plan"):
    st.success("Plan Approved and Executed")

if st.button("Reject AI Plan"):
    st.warning("Plan Rejected")

# Optional auto-refresh: allow user to enable periodic refresh instead of forcing a rerun every load
auto_refresh = st.sidebar.checkbox("Auto-refresh every 5s", value=False)
if auto_refresh:
    # Use Streamlit's built-in autorefresh helper if present; otherwise do a controlled rerun.
    try:
        from streamlit.runtime.scriptrunner import add_script_run_ctx  # type: ignore
    except Exception:
        # Fallback: call experimental_rerun once per user action is not desirable; we keep it manual.
        pass

