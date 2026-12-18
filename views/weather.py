# views/weather.py - current weather and 5-day forecast
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import engine
import weather_api

st.title("⛅ Weather Information")

if not weather_api.get_key():
    st.warning("No OpenWeather API key found. Create .streamlit/secrets.toml (see the README).")

a, b = st.columns(2)
state = a.selectbox("State", engine.STATES, key="w_state")
city = b.text_input("City or village", key="w_city")

if st.button("Get weather"):
    try:
        st.session_state["weather"] = weather_api.get_weather(city, state)
    except Exception as error:
        st.error(str(error))

w = st.session_state.get("weather")
if w:
    st.subheader("Current weather: " + w["place"])
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Temperature", str(round(w["temp"], 1)) + " °C")
    m2.metric("Humidity", str(round(w["humidity"])) + " %")
    m3.metric("Conditions", w["description"])
    m4.metric("Rain (last hour)", str(w["rain_now"]) + " mm" if w["rain_now"] else "None reported")

    if w["forecast"]:
        f = w["forecast"]
        st.subheader("5-day forecast")
        s1, s2, s3 = st.columns(3)
        s1.metric("Average temperature", str(round(sum(i["temp"] for i in f) / len(f), 1)) + " °C")
        s2.metric("Average humidity", str(round(sum(i["humidity"] for i in f) / len(f))) + " %")
        s3.metric("Total rain", str(round(sum(i["rain"] for i in f), 1)) + " mm")

        times = [i["time"] for i in f]
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=times, y=[i["rain"] for i in f], name="Rain (mm)", marker_color="#95D5B2"),
                      secondary_y=True)
        fig.add_trace(go.Scatter(x=times, y=[i["temp"] for i in f], name="Temperature (°C)",
                                 line=dict(color="#1B4332", width=3)), secondary_y=False)
        fig.update_yaxes(title_text="Temperature (°C)", secondary_y=False)
        fig.update_yaxes(title_text="Rain (mm per 3 hours)", secondary_y=True)
        fig.update_layout(height=380, plot_bgcolor="white")
        st.plotly_chart(fig)
    else:
        st.warning("Forecast not available. " + w["forecast_error"])

    st.info("Current weather and the forecast cover only the next few days. Crop choice depends on a whole "
            "season, so enter your expected seasonal rainfall on the Crop Recommendation page.")

    def send_to_recommendation():
        saved = st.session_state.setdefault("saved", dict(engine.DEFAULTS))
        saved["temp"] = float(min(50.0, max(0.0, round(w["temp"], 1))))
        saved["hum"] = int(min(100, max(0, round(w["humidity"]))))
        st.session_state["in_temp"] = saved["temp"]
        st.session_state["in_hum"] = saved["hum"]

    st.button("Use this temperature and humidity in Crop Recommendation", on_click=send_to_recommendation)
