# views/recommend.py - the main page: inputs, weather, results
import plotly.express as px
import streamlit as st
import database
import engine
import weather_api

user = st.session_state["user"]
prof = st.session_state["prof"]

st.title("🌾 Crop Recommendation")

# The input values are also copied into st.session_state["saved"], because Streamlit
# forgets widget values when you switch pages. This restores them when you come back.
saved = st.session_state.setdefault("saved", dict(engine.DEFAULTS))
for name, value in saved.items():
    st.session_state.setdefault("in_" + name, value)


def get_weather_clicked():
    city = st.session_state["in_city"] or st.session_state["in_district"]
    try:
        w = weather_api.get_weather(city, st.session_state["in_state"])
    except Exception as error:
        st.session_state["weather_error"] = str(error)
        return
    st.session_state["weather_error"] = ""
    st.session_state["weather"] = w
    # fill temperature and humidity (the user can still change them)
    st.session_state["in_temp"] = float(min(50.0, max(0.0, round(w["temp"], 1))))
    st.session_state["in_hum"] = int(min(100, max(0, round(w["humidity"]))))


def use_forecast_rain_clicked():
    total = sum(item["rain"] for item in st.session_state["weather"]["forecast"])
    st.session_state["in_rain"] = float(min(400.0, round(total, 1)))


# ---------- 1. location and weather ----------
with st.container(border=True):
    st.subheader("1. Location and weather")
    a, b, c = st.columns(3)
    a.selectbox("State", engine.STATES, key="in_state")
    b.text_input("District", key="in_district")
    c.text_input("City or village", key="in_city")

    st.button("Fetch weather for this location", on_click=get_weather_clicked)
    if st.session_state.get("weather_error"):
        st.error(st.session_state["weather_error"])

    w = st.session_state.get("weather")
    if w:
        st.success("Weather for " + w["place"] + ": temperature and humidity were filled in below. You can change them.")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Now: temperature", str(round(w["temp"], 1)) + " °C")
        m2.metric("Now: humidity", str(round(w["humidity"])) + " %")
        m3.metric("Now: conditions", w["description"])
        if w["forecast"]:
            forecast_rain = sum(item["rain"] for item in w["forecast"])
            m4.metric("5-day forecast rain", str(round(forecast_rain, 1)) + " mm")
            st.caption("Current weather and the 5-day forecast only describe the next few days. A crop grows for "
                       "months, so rainfall below should be your expected seasonal rainfall.")
            st.button("Use the 5-day forecast rain as the rainfall value", on_click=use_forecast_rain_clicked)
        else:
            st.warning("Forecast not available. " + w["forecast_error"])

    st.write("**Weather values used for the recommendation** (your values always override fetched ones)")
    x, y, z = st.columns(3)
    x.slider("Temperature (°C)", 0.0, 50.0, step=0.1, key="in_temp")
    y.slider("Humidity (%)", 0, 100, key="in_hum")
    z.number_input("Rainfall (dataset scale)", 0.0, 400.0, step=1.0, key="in_rain",
                   help="Rainfall in the dataset ranges from about 20 to 300.")

# ---------- 2. soil ----------
with st.container(border=True):
    st.subheader("2. Soil information")
    st.selectbox("Soil type", engine.SOIL_TYPES, key="in_soil",
                 help="Saved in your history, but not used in the score (the dataset has no soil type).")
    n, p, k = st.columns(3)
    n.number_input("Nitrogen (N)", 0, 200, key="in_N")
    p.number_input("Phosphorus (P)", 0, 200, key="in_P")
    k.number_input("Potassium (K)", 0, 250, key="in_K")
    st.slider("Soil pH", 3.0, 10.0, step=0.1, key="in_ph")

# remember everything for the next time this page opens
for name in saved:
    saved[name] = st.session_state["in_" + name]

# ---------- 3. run ----------
if st.button("Get crop recommendations"):
    user_input = {"N": st.session_state["in_N"], "P": st.session_state["in_P"], "K": st.session_state["in_K"],
                  "temperature": st.session_state["in_temp"], "humidity": st.session_state["in_hum"],
                  "ph": st.session_state["in_ph"], "rainfall": st.session_state["in_rain"]}
    result = engine.recommend(user_input, prof)

    location = {"state": st.session_state["in_state"], "district": st.session_state["in_district"],
                "city": st.session_state["in_city"]}
    top_list = [{"crop": crop, "score": float(score)} for crop, score in result["top"].items()]
    database.save_history(user["id"], location, st.session_state["in_soil"], user_input, top_list)

    st.session_state["result"] = {"input": user_input, "result": result, "soil": st.session_state["in_soil"]}

# ---------- 4. results ----------
saved_result = st.session_state.get("result")
if saved_result:
    user_input = saved_result["input"]
    result = saved_result["result"]

    st.divider()
    st.header("Results")

    if result["verdict"] == "none":
        st.error("No crop in the dataset matches these conditions well (best score " + str(result["best"]) +
                 "%, below the minimum of " + str(engine.MIN_SCORE) + "%). Please check your values or ask a local "
                 "agricultural expert.")
    else:
        if result["verdict"] == "moderate":
            st.warning("Only a moderate match was found. Check the 'Big difference' notes below.")
        columns = st.columns(len(result["top"]))
        rank = 1
        for column, (crop, score) in zip(columns, result["top"].items()):
            with column.container(border=True):
                st.caption("Rank " + str(rank))
                st.subheader(engine.icon(crop) + " " + engine.pretty(crop))
                st.metric("Suitability score", str(score) + "%")
                st.progress(score / 100)
                st.write(engine.reason(crop, user_input, prof))
            rank += 1

    for note in result["notes"]:
        st.info(note)
    if saved_result["soil"] != "Not sure":
        st.info("Soil type (" + saved_result["soil"] + ") is saved in your history but is not used in the score, "
                "because the dataset has no soil type.")
    st.caption("These are data-based suggestions, not guaranteed agricultural recommendations. "
               "Please confirm with a soil test and your local Krishi Vigyan Kendra (KVK).")

    if result["verdict"] != "none":
        st.subheader("Why these crops?")
        for crop in result["top"].index:
            table = engine.explain(crop, user_input, prof)
            with st.expander(engine.icon(crop) + " " + engine.pretty(crop) + " - comparison with your values"):
                st.dataframe(table, hide_index=True)
                fig = px.bar(table, x="Parameter", y="Difference", color_discrete_sequence=["#2D6A4F"],
                             labels={"Difference": "Difference (in spreads)"})
                fig.add_hline(y=2, line_dash="dash", line_color="red")
                fig.update_layout(height=300, plot_bgcolor="white")
                st.plotly_chart(fig)
                st.caption("Bars above the red line (2) are a significant difference. Lower is better.")

        st.subheader("Scores of all 22 crops")
        all_scores = result["scores"].sort_values().reset_index()
        all_scores.columns = ["crop", "score"]
        all_scores["crop"] = all_scores["crop"].map(engine.pretty)
        fig = px.bar(all_scores, x="score", y="crop", orientation="h", color_discrete_sequence=["#2D6A4F"],
                     labels={"score": "Suitability score (%)", "crop": ""})
        fig.update_layout(height=600, plot_bgcolor="white")
        st.plotly_chart(fig)
