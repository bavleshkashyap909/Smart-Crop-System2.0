# app.py - main file. Run with:  streamlit run app.py
# Shows the login / register screen, and after login the sidebar with all pages.
import streamlit as st
import database
import engine

st.set_page_config(page_title="Smart Crop Recommendation System", page_icon="🌱", layout="wide")

# a little custom CSS: green buttons, rounded boxes, dark green headings
st.markdown("""
<style>
h1, h2, h3 { color: #1B4332; }
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    background-color: #2D6A4F; color: white; border: none; border-radius: 10px; width: 100%; }
.stButton > button:hover, .stFormSubmitButton > button:hover { background-color: #1B4332; color: white; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; background: white; }
div[data-testid="stMetric"] { background: white; border: 1px solid #DDE8D8; border-radius: 14px; padding: 10px 14px; }
section[data-testid="stSidebar"] { background: white; }
</style>
""", unsafe_allow_html=True)

database.init_db()

# load the dataset once and keep it in the session
if "df" not in st.session_state:
    st.session_state["df"] = engine.load_data()
    st.session_state["prof"] = engine.make_profiles(st.session_state["df"])


def login_page():
    left, middle, right = st.columns([1, 1.5, 1])
    with middle:
        st.title("🌱 Smart Crop Recommendation System")
        st.write("Enter your soil and weather values and get data-based crop suggestions.")
        tab1, tab2 = st.tabs(["Login", "Register"])

        with tab1:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                clicked = st.form_submit_button("Login")
            if clicked:
                user = database.login(username, password)
                if user:
                    st.session_state["user"] = user
                    st.rerun()
                else:
                    st.error("Wrong username or password.")

        with tab2:
            with st.form("register_form"):
                new_user = st.text_input("Username", key="r_user")
                email = st.text_input("Email", key="r_email")
                pw = st.text_input("Password", type="password", key="r_pw")
                pw2 = st.text_input("Confirm password", type="password", key="r_pw2")
                clicked = st.form_submit_button("Create account")
            if clicked:
                ok, message = database.register(new_user, email, pw, pw2)
                if ok:
                    st.success(message)
                else:
                    st.error(message)


if "user" not in st.session_state:
    login_page()
else:
    pages = [
        st.Page("views/home.py", title="Home Dashboard", icon="🏠", default=True),
        st.Page("views/recommend.py", title="Crop Recommendation", icon="🌾"),
        st.Page("views/weather.py", title="Weather Information", icon="⛅"),
        st.Page("views/history.py", title="Recommendation History", icon="🕘"),
        st.Page("views/about.py", title="About Project", icon="ℹ️"),
    ]
    page = st.navigation(pages)

    st.sidebar.write("👤 Logged in as **" + st.session_state["user"]["username"] + "**")
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    page.run()
