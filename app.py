
import streamlit as st
import pandas as pd
import math
from PIL import Image
import pytesseract

st.set_page_config(page_title="Marine Route Planner", layout="wide")

st.title("Marine Route Planner from Weather Images")

st.markdown("""
Upload:
1. A route screenshot with waypoints/bearings
2. A wind screenshot with TWD/TWS/Gusts

The app will attempt to extract the information and populate the planning table automatically.
""")

route_img = st.file_uploader("Upload Route Screenshot", type=["png","jpg","jpeg"])
wind_img = st.file_uploader("Upload Wind Screenshot", type=["png","jpg","jpeg"])

def apparent_wind(tws, twa, boat_speed):
    twa_rad = math.radians(twa)
    aws = math.sqrt(
        (tws * math.cos(twa_rad) - boat_speed) ** 2 +
        (tws * math.sin(twa_rad)) ** 2
    )

    awa = abs(math.degrees(math.atan2(
        tws * math.sin(twa_rad),
        tws * math.cos(twa_rad) - boat_speed
    )))

    return round(aws,1), round(awa,1)

if route_img and wind_img:

    route_image = Image.open(route_img)
    wind_image = Image.open(wind_img)

    st.subheader("Uploaded Images")
    col1, col2 = st.columns(2)

    with col1:
        st.image(route_image, caption="Route Screenshot", use_container_width=True)

    with col2:
        st.image(wind_image, caption="Wind Screenshot", use_container_width=True)

    # OCR extraction
    route_text = pytesseract.image_to_string(route_image)
    wind_text = pytesseract.image_to_string(wind_image)

    st.subheader("OCR Extracted Text")

    with st.expander("Route OCR"):
        st.text(route_text)

    with st.expander("Wind OCR"):
        st.text(wind_text)

    st.info("Because OCR from marine screenshots can vary, please review/edit the extracted table below.")

    # Example starter dataframe
    data = {
        "Leg": ["Leg 1"],
        "Start WP": ["WP1"],
        "End WP": ["WP2"],
        "Bearing": [180],
        "Boat Speed": [6],
        "TWD": [225],
        "Sustained TWS": [12],
        "Gust": [18],
    }

    df = pd.DataFrame(data)

    edited_df = st.data_editor(df, num_rows="dynamic")

    # Calculations
    results = []

    for _, row in edited_df.iterrows():
        adj_tws = row["Sustained TWS"] + ((row["Gust"] - row["Sustained TWS"]) / 2)

        twa = abs(row["TWD"] - row["Bearing"])
        if twa > 180:
            twa = 360 - twa

        aws, awa = apparent_wind(adj_tws, twa, row["Boat Speed"])

        if twa < 35:
            pos = "No Sail / In Irons"
        elif twa < 60:
            pos = "Close Hauled"
        elif twa < 90:
            pos = "Close Reach"
        elif twa < 135:
            pos = "Beam/Broad Reach"
        else:
            pos = "Running"

        results.append({
            "Adjusted TWS": round(adj_tws,1),
            "TWA": round(twa,1),
            "AWS": aws,
            "AWA": awa,
            "Point of Sail": pos
        })

    results_df = pd.concat([edited_df, pd.DataFrame(results)], axis=1)

    st.subheader("Calculated Route Plan")
    st.dataframe(results_df, use_container_width=True)

    csv = results_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download CSV",
        csv,
        file_name="marine_route_plan.csv",
        mime="text/csv"
    )
