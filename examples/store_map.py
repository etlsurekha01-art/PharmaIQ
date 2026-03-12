import streamlit as st
import pandas as pd
import random
import time
import json
from urllib.parse import urlencode
from urllib.request import urlopen, Request

st.title("PharmaIQ Store Network")

st.sidebar.subheader("Store data options")
use_random = st.sidebar.checkbox("Generate random stores (lat 8–30, lon 70–90)", value=False)

# Reverse geocoding options
do_reverse = st.sidebar.checkbox("Add location names (reverse geocode)", value=False)
max_reverse = st.sidebar.slider("Max reverse geocodes", min_value=1, max_value=100, value=20)

if use_random:
    count = st.sidebar.slider("Number of random stores", min_value=4, max_value=200, value=20)
    store_data = pd.DataFrame({
        "store": [f"Store {i+1}" for i in range(count)],
        "lat": [random.uniform(8, 30) for _ in range(count)],
        "lon": [random.uniform(70, 90) for _ in range(count)]
    })
else:
    store_data = pd.DataFrame({
        "store": ["Store 1", "Store 2", "Store 3", "Store 4"],
        "lat": [28.61, 28.63, 28.59, 28.67],
        "lon": [77.23, 77.21, 77.25, 77.20]
    })

st.subheader("Store locations")
st.write(store_data)


# Reverse-geocode lat/lon to a human-friendly location name using Nominatim (OpenStreetMap)
def _reverse_geocode(lat, lon, user_agent="pharmaiq-demo/1.0"):
    # Use the Nominatim public API. This is polite, rate-limited, and should be used sparingly.
    base = "https://nominatim.openstreetmap.org/reverse"
    params = {"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 10, "addressdetails": 0}
    url = f"{base}?{urlencode(params)}"
    req = Request(url, headers={"User-Agent": user_agent})
    try:
        with urlopen(req, timeout=10) as resp:
            data = json.load(resp)
            # prefer display_name if present
            return data.get("display_name") or data.get("name") or None
    except Exception:
        return None

if do_reverse:
    # simple in-memory cache for this run
    cache = {}
    names = []
    limit = min(max_reverse, len(store_data))
    for i, row in store_data.iterrows():
        if i >= limit:
            names.append(None)
            continue
        key = (round(float(row["lat"]), 4), round(float(row["lon"]), 4))
        if key in cache:
            names.append(cache[key])
            continue
        name = _reverse_geocode(row["lat"], row["lon"])
        # Respectful pause to avoid hammering public API
        time.sleep(1.0)
        cache[key] = name
        names.append(name)

    # Pad remaining rows (if any) with None
    if len(names) < len(store_data):
        names.extend([None] * (len(store_data) - len(names)))

    store_data = store_data.copy()
    store_data["location"] = names
    st.write("Reverse geocode results (first rows):")
    st.write(store_data[["store", "lat", "lon", "location"]].head(20))

    # Show map with hoverable location labels via pydeck if available; fallback to st.map
    try:
        import pydeck as pdk

        tooltip = {"html": "<b>{location}</b>", "style": {"color": "#000000"}}
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=store_data.dropna(subset=["lat", "lon"]),
            get_position="[lon, lat]",
            get_radius=50000,
            get_fill_color="[255, 140, 0, 200]",
            pickable=True,
        )
        view_state = pdk.ViewState(latitude=store_data["lat"].mean(), longitude=store_data["lon"].mean(), zoom=4)
        r = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip)
        st.pydeck_chart(r)
    except Exception:
        st.map(store_data)
else:
    st.map(store_data)
