import streamlit as st
import pandas as pd
import random
import json
import time
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from pathlib import Path

from pharmaiq.dashboard import auth

# Authentication gate
if not auth.is_authenticated():
    auth.show_login()
    st.stop()
else:
    auth.show_logout()

st.set_page_config(layout="wide")

# HEADER
st.title("PharmaIQ Executive Control Center")
st.caption("Autonomous Health Retail Intelligence Platform")

st.divider()

# KPI ROW
k1, k2, k3, k4 = st.columns(4)

k1.metric("AI Confidence Score", "87%", "+3%")
k2.metric("Stores at Risk", "4", "-1")
k3.metric("Prevented Loss (Est.)", "$12.4k", "+8%")
k4.metric("Forecast ROI", "1.8x", "+0.2x")

st.divider()

# MAP + COLD CHAIN
col1, col2 = st.columns(2)

with col1:
    st.subheader("Store Risk Map")

    map_data = pd.DataFrame({
        "lat": [random.uniform(8, 28) for _ in range(20)],
        "lon": [random.uniform(70, 88) for _ in range(20)],
    })

    # Show the raw coordinates so we can confirm points are present
    st.write("Store coordinates (lat / lon)")
    st.dataframe(map_data)

    # Reverse geocoding UI
    do_reverse = st.checkbox("Show location names (reverse-geocode)", value=False)
    max_lookups = st.slider("Max reverse lookups", min_value=1, max_value=50, value=10)

    # persistent cache path for executive dashboard
    _cache_path = Path("data/reverse_cache_exec.json")
    if _cache_path.exists():
        try:
            _cache = json.loads(_cache_path.read_text())
        except Exception:
            _cache = {}
    else:
        _cache = {}

    def _reverse_geocode(lat, lon, user_agent="pharmaiq-exec/1.0"):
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

    display_df = map_data.copy()
    if do_reverse:
        names = []
        limit = min(len(display_df), max_lookups)
        for i, r in display_df.iterrows():
            if i >= limit:
                names.append(None)
                continue
            key = f"{round(float(r['lat']),4)},{round(float(r['lon']),4)}"
            if key in _cache:
                names.append(_cache[key])
                continue
            name = _reverse_geocode(r['lat'], r['lon'])
            time.sleep(1.0)
            _cache[key] = name
            names.append(name)
        if len(names) < len(display_df):
            names.extend([None] * (len(display_df) - len(names)))
        display_df['location'] = names
        try:
            _cache_path.parent.mkdir(parents=True, exist_ok=True)
            _cache_path.write_text(json.dumps(_cache))
        except Exception:
            pass

    use_pydeck = st.checkbox("Use pydeck map with labels", value=False)
    if use_pydeck:
        try:
            import pydeck as pdk

            df = display_df.dropna(subset=["lat", "lon"]).copy()
            df["coordinates"] = df.apply(lambda r: [r["lon"], r["lat"]], axis=1)
            scatter = pdk.Layer(
                "ScatterplotLayer",
                data=df,
                get_position="coordinates",
                get_radius=20000,
                get_fill_color="[255,0,0,160]",
                pickable=True,
            )
            label_field = "location" if "location" in df.columns else "lat"
            text = pdk.Layer(
                "TextLayer",
                data=df,
                get_position="coordinates",
                get_text=label_field,
                get_size=12,
                get_color=[0, 0, 0],
                get_alignment_baseline="bottom",
            )
            view = pdk.ViewState(latitude=df["lat"].mean(), longitude=df["lon"].mean(), zoom=6)
            deck = pdk.Deck(layers=[scatter, text], initial_view_state=view)
            st.pydeck_chart(deck)
        except Exception:
            st.warning("pydeck not available; falling back to st.map")
            st.map(display_df)
    else:
        st.map(display_df)

with col2:
    st.subheader("Cold Chain Monitoring")

    temp = pd.DataFrame({
        "Temperature": [random.uniform(2, 9) for _ in range(20)]
    })

    st.line_chart(temp)

st.divider()

# EPIDEMIC + FORECAST
col3, col4 = st.columns(2)

with col3:
    st.subheader("Epidemic Intelligence")

    disease = pd.DataFrame({
        "Disease": ["COVID", "Dengue", "Flu", "Malaria"],
        "Risk": [70, 85, 40, 55],
    })

    st.bar_chart(disease.set_index("Disease"))

with col4:
    st.subheader("Supply Chain Forecast")

    forecast = pd.DataFrame({
        "Drug": ["Paracetamol", "Insulin", "Dengue Kit", "ORS"],
        "Demand Increase %": [35, 10, 65, 20],
    })

    st.bar_chart(forecast.set_index("Drug"))

st.divider()

# AI TIMELINE
st.subheader("AI Decision Timeline")

timeline = [
"Event detected: Dengue outbreak",
"PULSE agent forecast demand spike",
"SOMA detected inventory shortage",
"Planner recommended reorder",
"Critique requested human approval",
"Action executed: reorder placed"
]

for step in timeline:
    st.write("•", step)

st.button("Approve Decision")