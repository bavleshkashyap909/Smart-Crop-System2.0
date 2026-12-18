# views/history.py - previous recommendations of the logged-in user only
import pandas as pd
import streamlit as st
import database
import engine

user = st.session_state["user"]
st.title("🕘 Recommendation History")

history = database.get_history(user["id"])
if not history:
    st.info("You have no saved recommendations yet.")
else:
    rows = []
    for h in history:
        place = ", ".join(part for part in [h["city"], h["district"], h["state"]] if part) or "-"
        crops = "; ".join(engine.pretty(t["crop"]) + " (" + str(round(t["score"], 1)) + "%)" for t in h["top_crops"])
        rows.append({"Date": h["created_at"], "Location": place, "Soil": h["soil_type"],
                     "N": h["n"], "P": h["p"], "K": h["k"], "pH": h["ph"],
                     "Temp (°C)": h["temperature"], "Humidity (%)": h["humidity"], "Rainfall": h["rainfall"],
                     "Recommended crops": crops or "No suitable crop"})
    table = pd.DataFrame(rows)
    st.dataframe(table, hide_index=True)
    st.download_button("Download as CSV", table.to_csv(index=False).encode("utf-8"),
                       file_name="my_history.csv", mime="text/csv")
