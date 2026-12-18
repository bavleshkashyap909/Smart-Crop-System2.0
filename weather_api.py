# weather_api.py
# Gets current weather and a 5-day forecast from OpenWeather.
import os
import requests

URL = "https://api.openweathermap.org"


def get_key():
    try:
        import streamlit as st
        key = st.secrets.get("OPENWEATHER_API_KEY", "")
    except Exception:          # secrets.toml does not exist
        key = ""
    return (key or os.environ.get("OPENWEATHER_API_KEY", "")).strip()


def call(path, params, what):
    """One request. Raises Exception with a readable message if something goes wrong."""
    try:
        r = requests.get(URL + path, params=params, timeout=10)
    except requests.exceptions.RequestException:
        raise Exception("Could not reach the weather service. Check your internet connection.")
    if r.status_code == 401:
        raise Exception("API key rejected. A new key can take a few hours to start working.")
    if r.status_code != 200:
        try:
            detail = r.json().get("message", "")
        except ValueError:
            detail = ""
        raise Exception(f"Weather error {r.status_code} while fetching {what}. {detail}")
    return r.json()


def get_weather(city, state):
    key = get_key()
    if not key:
        raise Exception("No OpenWeather API key found. See the README (secrets.toml).")
    if not city.strip():
        raise Exception("Please enter a city or village.")

    # step 1: place name -> latitude/longitude
    places = call("/geo/1.0/direct", {"q": city.strip() + ",IN", "limit": 5, "appid": key}, "the place")
    if not places:
        raise Exception(f"Could not find '{city}'. Try a bigger nearby town.")
    place = places[0]
    for p in places:                       # prefer the match from the chosen state
        if state and p.get("state", "").lower() == state.lower():
            place = p
    where = {"lat": place["lat"], "lon": place["lon"], "units": "metric", "appid": key}

    # step 2: current weather (required)
    now = call("/data/2.5/weather", where, "current weather")
    result = {
        "place": place["name"] + ", " + place.get("state", ""),
        "temp": now["main"]["temp"],
        "humidity": now["main"]["humidity"],
        "description": now["weather"][0]["description"].title(),
        "rain_now": now.get("rain", {}).get("1h", 0.0),
        "forecast": [], "forecast_error": "",
    }

    # step 3: 5-day forecast (if this fails we still show the current weather)
    try:
        data = call("/data/2.5/forecast", where, "the forecast")
        for item in data["list"]:
            result["forecast"].append({"time": item["dt_txt"], "temp": item["main"]["temp"],
                                       "humidity": item["main"]["humidity"],
                                       "rain": item.get("rain", {}).get("3h", 0.0)})
    except Exception as e:
        result["forecast_error"] = str(e)
    return result


# run "python weather_api.py Delhi" to test your key outside the app
if __name__ == "__main__":
    import sys
    from pathlib import Path
    import re
    text = (Path(__file__).parent / ".streamlit" / "secrets.toml").read_text()
    os.environ["OPENWEATHER_API_KEY"] = re.search(r'"([^"]+)"', text).group(1)
    w = get_weather(sys.argv[1] if len(sys.argv) > 1 else "Delhi", "")
    print(w["place"], w["temp"], w["humidity"], w["description"], "| forecast items:", len(w["forecast"]), w["forecast_error"])
