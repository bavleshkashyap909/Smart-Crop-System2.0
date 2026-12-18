# Smart Crop Recommendation System

Rule-based crop suggestions using Python, Streamlit, Pandas, Plotly, SQLite and the OpenWeather API.
No AI or machine learning.

## How to run (VS Code)

1. Open the `Smart-Crop-System` folder in VS Code (File > Open Folder).
2. Open a terminal (Terminal > New Terminal) and install the packages:
   ```
   pip install -r requirements.txt
   ```
3. Weather key: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
   and paste your OpenWeather key between the quotes.
4. Start the app:
   ```
   streamlit run app.py
   ```
5. Register an account and log in.

To test your weather key outside the app: `python weather_api.py Delhi`

## Files

| File | What it does |
|---|---|
| `app.py` | Main file: login / register, sidebar menu, CSS |
| `engine.py` | Recommendation logic (profiles, scoring, explanation) |
| `database.py` | SQLite tables, password hashing, login, history |
| `weather_api.py` | OpenWeather: current weather and 5-day forecast |
| `views/home.py` | Home dashboard |
| `views/recommend.py` | Main page: inputs and results |
| `views/weather.py` | Weather page |
| `views/history.py` | Your previous recommendations |
| `views/about.py` | Explains the method and limitations |
| `data/crop_recommendation.csv` | Original dataset (not modified) |

## How the score works

For each crop and each of the 7 parameters:
`distance = |your value - crop median| / crop spread` (capped at 3).
`score = 100 x (1 - average distance / 3)`. The top 3 crops are shown.
If the best score is below 50 the app says no suitable crop was found.

Spread = (75th percentile - 25th percentile) / 1.349.

## Notes

- Soil type is saved in history but not used in the score (the dataset has no soil column).
- Fertilizer advice and verified crop details (season, duration) are not included.
- Results are data-based suggestions, not guaranteed agricultural advice.
