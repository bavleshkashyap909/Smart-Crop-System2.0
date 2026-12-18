# views/home.py - dashboard
from collections import Counter
import pandas as pd
import plotly.express as px
import streamlit as st
import database
import engine

user = st.session_state["user"]
df = st.session_state["df"]
prof = st.session_state["prof"]

st.title("🌱 Welcome, " + user["username"])
st.write("Describe your soil and weather, and see which of the 22 crops in our dataset matches best.")

# shortcuts
c1, c2, c3 = st.columns(3)
with c1.container(border=True):
    st.subheader("🌾 Crop Recommendation")
    st.write("Get the top 3 crops for your conditions.")
    st.page_link("views/recommend.py", label="Open")
with c2.container(border=True):
    st.subheader("⛅ Weather")
    st.write("Current weather and 5-day forecast.")
    st.page_link("views/weather.py", label="Open")
with c3.container(border=True):
    st.subheader("🕘 History")
    st.write("Your previous recommendations.")
    st.page_link("views/history.py", label="Open")

# numbers
history = database.get_history(user["id"])
first_crops = [h["top_crops"][0]["crop"] for h in history if h["top_crops"]]
favourite = engine.pretty(Counter(first_crops).most_common(1)[0][0]) if first_crops else "-"

m1, m2, m3, m4 = st.columns(4)
m1.metric("Your recommendations", len(history))
m2.metric("Crops in dataset", df["label"].nunique())
m3.metric("Dataset records", len(df))
m4.metric("Your most common #1 crop", favourite)

# latest weather the user fetched
weather = st.session_state.get("weather")
if weather:
    st.subheader("Latest weather you checked")
    a, b, c = st.columns(3)
    a.metric(weather["place"], str(round(weather["temp"], 1)) + " °C")
    b.metric("Humidity", str(round(weather["humidity"])) + " %")
    c.metric("Conditions", weather["description"])

# statistics chart
st.subheader("Crop statistics from the dataset")
param = st.selectbox("Parameter", engine.FEATURES, format_func=lambda f: engine.NAMES[f])
medians = prof["median"][param].sort_values().reset_index()
medians.columns = ["crop", "value"]
medians["crop"] = medians["crop"].map(engine.pretty)
fig = px.bar(medians, x="value", y="crop", orientation="h", color_discrete_sequence=["#2D6A4F"],
             labels={"value": "Median " + engine.NAMES[param], "crop": ""})
fig.update_layout(height=600, plot_bgcolor="white")
st.plotly_chart(fig)
st.caption("These are values observed in the dataset, not verified crop requirements.")

# crop information
st.subheader("Crop information (observed in dataset)")
crop = st.selectbox("Choose a crop", list(prof["median"].index), format_func=engine.pretty)
info = pd.DataFrame({
    "Parameter": [engine.NAMES[f] for f in engine.FEATURES],
    "Minimum": [prof["min"].loc[crop, f] for f in engine.FEATURES],
    "Median": [prof["median"].loc[crop, f] for f in engine.FEATURES],
    "Maximum": [prof["max"].loc[crop, f] for f in engine.FEATURES],
}).round(1)
st.dataframe(info, hide_index=True)
st.caption("Soil type, growing season and crop duration are not in this dataset, so they are not shown.")

# previous recommendations
st.subheader("Previous recommendations")
if not history:
    st.info("No recommendations yet.")
else:
    rows = []
    for h in history[:5]:
        crops = ", ".join(engine.pretty(t["crop"]) + " (" + str(round(t["score"])) + "%)" for t in h["top_crops"])
        rows.append({"Date": h["created_at"], "City": h["city"] or "-", "Top crops": crops or "No suitable crop"})
    st.dataframe(pd.DataFrame(rows), hide_index=True)
