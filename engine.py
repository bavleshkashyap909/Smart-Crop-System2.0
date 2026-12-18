# engine.py
# The crop recommendation logic. Only pandas and simple maths, no machine learning.
from pathlib import Path
import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "crop_recommendation.csv"

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

NAMES = {"N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)",
         "temperature": "Temperature (°C)", "humidity": "Humidity (%)",
         "ph": "Soil pH", "rainfall": "Rainfall"}

# (min, max) allowed for each input
LIMITS = {"N": (0, 200), "P": (0, 200), "K": (0, 250), "temperature": (0.0, 50.0),
          "humidity": (0, 100), "ph": (3.0, 10.0), "rainfall": (0.0, 400.0)}

SOIL_TYPES = ["Not sure", "Sandy", "Clayey", "Loamy", "Silty", "Black", "Red", "Alluvial"]

STATES = ["", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
          "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
          "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
          "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
          "Delhi", "Jammu and Kashmir", "Ladakh", "Chandigarh", "Puducherry"]

# starting values for the input boxes
DEFAULTS = {"state": "", "district": "", "city": "", "soil": "Not sure", "N": 50, "P": 50, "K": 40,
            "ph": 6.5, "temp": 25.0, "hum": 70, "rain": 100.0}

GOOD_SCORE = 70   # best score at or above this = good match
MIN_SCORE = 50    # best score below this = no suitable crop

EMOJI = {"rice": "🌾", "maize": "🌽", "banana": "🍌", "mango": "🥭", "grapes": "🍇",
         "watermelon": "🍉", "muskmelon": "🍈", "apple": "🍎", "orange": "🍊", "coconut": "🥥",
         "coffee": "☕", "papaya": "🍈"}


def pretty(crop):
    names = {"kidneybeans": "Kidney Beans", "pigeonpeas": "Pigeon Peas", "mothbeans": "Moth Beans",
             "mungbean": "Mung Bean", "blackgram": "Black Gram"}
    return names.get(crop, crop.title())


def icon(crop):
    return EMOJI.get(crop, "🌱")


def load_data():
    df = pd.read_csv(DATA_FILE)
    df["label"] = df["label"].str.strip().str.lower()
    return df.dropna()


def make_profiles(df):
    """Min, median, max and 'spread' of every parameter for every crop."""
    g = df.groupby("label")[FEATURES]
    q1 = g.quantile(0.25)
    q3 = g.quantile(0.75)

    # spread = width of the middle 50% of values / 1.349
    # (1.349 makes it comparable to a standard deviation but ignores extreme values)
    spread = (q3 - q1) / 1.349

    # a tiny spread would make the score too strict, so keep it at least 3% of the full range
    low, high = df[FEATURES].min(), df[FEATURES].max()
    spread = spread.clip(lower=0.03 * (high - low), axis=1)

    return {"min": g.min(), "median": g.median(), "max": g.max(),
            "spread": spread, "low": low, "high": high}


def score_crops(user, prof):
    """Score for every crop from 0 to 100. Higher = closer to the crop's typical values."""
    x = pd.Series(user)[FEATURES]
    # how many 'spreads' away is the user's value from the crop's median?
    z = (prof["median"] - x).abs() / prof["spread"]
    z = z.clip(upper=3)                 # one very bad parameter cannot ruin everything
    avg = z.mean(axis=1)                # average over the 7 parameters
    scores = 100 * (1 - avg / 3)
    return scores.round(1).sort_values(ascending=False)


def explain(crop, user, prof):
    """Table comparing the user's values with one crop."""
    rows = []
    for f in FEATURES:
        z = abs(user[f] - prof["median"].loc[crop, f]) / prof["spread"].loc[crop, f]
        if z <= 1:
            status = "Close match"
        elif z <= 2:
            status = "Moderate difference"
        else:
            status = "Significant difference"
        rows.append({"Parameter": NAMES[f], "Your value": round(user[f], 1),
                     "Crop median": round(prof["median"].loc[crop, f], 1),
                     "Observed min": round(prof["min"].loc[crop, f], 1),
                     "Observed max": round(prof["max"].loc[crop, f], 1),
                     "Difference": round(z, 2), "Status": status})
    return pd.DataFrame(rows)


def reason(crop, user, prof):
    table = explain(crop, user, prof)
    close = table[table["Status"] == "Close match"]["Parameter"].tolist()
    far = table[table["Status"] == "Significant difference"]["Parameter"].tolist()
    text = f"Close to typical values on {len(close)} of 7 parameters."
    if far:
        text += " Big difference in: " + ", ".join(far) + "."
    return text


def recommend(user, prof):
    scores = score_crops(user, prof)
    best = scores.iloc[0]

    if best >= GOOD_SCORE:
        verdict = "good"
    elif best >= MIN_SCORE:
        verdict = "moderate"
    else:
        verdict = "none"

    top = scores.head(3) if verdict != "none" else scores.head(0)

    # warn if a value is outside everything seen in the dataset
    notes = []
    for f in FEATURES:
        if user[f] < prof["low"][f] or user[f] > prof["high"][f]:
            notes.append(f"{NAMES[f]} = {user[f]} is outside the dataset range "
                         f"({prof['low'][f]:g} to {prof['high'][f]:g}), so the result is less reliable.")
    return {"scores": scores, "top": top, "verdict": verdict, "best": best, "notes": notes}
