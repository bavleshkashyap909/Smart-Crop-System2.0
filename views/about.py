# views/about.py
import streamlit as st

st.title("ℹ️ About This Project")

st.markdown("""
### What it is
A college project that suggests crops from soil and weather values using **Python, Pandas and simple
maths**. It does not use artificial intelligence or machine learning, and no model is trained.

### The data
A table of 2,200 records (100 for each of 22 crops). Each record has Nitrogen, Phosphorus, Potassium,
temperature, humidity, pH and rainfall. When the app starts, it calculates the **minimum, median,
maximum and spread** of every parameter for every crop.

### How the score is calculated
For every crop and each of the 7 parameters:

1. **Distance** = |your value - crop median| / crop spread
   (spread = how much that parameter normally varies for that crop).
2. The distance is **capped at 3**, so one extreme value cannot hide how well the others match.
3. The 7 distances are **averaged**.
4. **Score** = 100 x (1 - average distance / 3). A higher score means closer to the crop's typical values.

The top 3 crops are shown. A parameter with a distance above 2 is marked as a *significant difference*.
If the best score is below 50%, the app says that no suitable crop was found.

### Why median and spread, not just min and max?
Many crops have overlapping min-max ranges, so "inside the range" matches several crops at once.
Using the median and the normal spread separates the crops much better.

### Limitations
- The scores compare your values with **values recorded in this dataset**. They are not proven
  agricultural requirements and do not guarantee a good harvest.
- Soil type, growing season, irrigation, price and local conditions are not part of the score.
- The dataset does not state the unit of rainfall, so enter an expected seasonal value on a similar scale.
- Always confirm with a soil test and your local Krishi Vigyan Kendra (KVK).

### Technology
Python, Streamlit, Pandas, NumPy, Plotly, SQLite, OpenWeather API.
""")
