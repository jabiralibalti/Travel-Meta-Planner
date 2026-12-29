import folium
import streamlit as st
from streamlit_folium import st_folium
from agent import run_agent

MODEL = "gemini-3.5-flash-lite"

st.set_page_config(page_title="TravelMate AI", page_icon="🧭", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700&display=swap');

/* Background */
.stApp {background: linear-gradient(160deg,#e3f6f5 0%,#f7fbff 45%,#fff3e0 100%); background-attachment: fixed;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {background: transparent;}
.block-container {max-width: 860px;}

/* Black text */
.stApp, .stApp p, .stApp li, .stApp label, .stApp td, .stApp th, .stApp strong,
[data-testid="stCaptionContainer"] {color: #111 !important;}
h1, h2, h3, h4 {font-family: 'Bricolage Grotesque', sans-serif; color: #111 !important;}
.stApp a {color: #0b5ed7 !important;}
.stApp code {color: #111 !important; background: #eef2f3 !important;}
.stApp pre {background: #eef2f3 !important;}

/* Sidebar */
[data-testid="stSidebar"] {background: linear-gradient(180deg,#c9ece8,#fde8c8); border-right: 3px solid #0f6e66;}

/* Chat messages */
[data-testid="stChatMessage"] {background: #fff; border: 1px solid #d5e5e3; border-radius: 16px;
  padding: 16px; box-shadow: 0 4px 14px rgba(15,110,102,.08);}

/* Buttons */
.stButton button {background: #fff; border: 1.5px solid #0f6e66; border-radius: 12px; width: 100%; padding: 10px;}
.stButton button:hover {background: #d9f2ef; border-color: #e8a33d;}

/* Chat input */
[data-testid="stChatInput"], [data-testid="stChatInput"] div {background: #fff !important;}
[data-testid="stChatInput"] {border: 2px solid #0f6e66; border-radius: 16px;}
[data-testid="stChatInput"] textarea {color: #111 !important; -webkit-text-fill-color: #111; caret-color: #111;}
[data-testid="stChatInput"] textarea::placeholder {color: #666 !important; -webkit-text-fill-color: #666;}
</style>""", unsafe_allow_html=True)


def secret(name):
    try:
        return str(st.secrets.get(name, "")).strip()
    except FileNotFoundError:
        return ""


gemini_key = secret("GEMINI_API_KEY")
tavily_key = secret("TAVILY_API_KEY")


def reset():
    st.session_state.messages = []
    st.session_state.trip = {"itinerary": None, "markers": [], "used": []}


if "messages" not in st.session_state:
    reset()

with st.sidebar:
    st.title("🧭 TravelMate AI")
    st.caption("Your intelligent travel planning agent")
    st.button("➕ New chat", on_click=reset)

trip = st.session_state.trip
prompt = st.chat_input("Where would you like to go?")

if not st.session_state.messages:
    st.title("✈️ Where to next?")
    st.write("Plan a trip, check the weather or find places worth visiting.")
    for text in ["🏞️ Plan a 3-day trip to Islamabad with 25,000 PKR. I like history and nature.",
                 "🌦️ What is the weather in Murree this week?",
                 "🕌 Find historical places to visit in Lahore."]:
        if st.button(text):
            prompt = text

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("tools"):
            st.caption("Tools used: " + ", ".join(m["tools"]))

if prompt:
    if not gemini_key:
        st.error("GEMINI_API_KEY was not found in Streamlit secrets.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        trip["used"] = []
        try:
            with st.spinner("Planning your trip…"):
                reply = run_agent(st.session_state.messages, trip, gemini_key, tavily_key, MODEL)
            st.session_state.messages.append(
                {"role": "assistant", "content": reply, "tools": list(dict.fromkeys(trip["used"]))})
            st.rerun()
        except Exception as e:
            st.session_state.messages.pop()
            st.error(f"Request failed: {str(e).replace(gemini_key, '***')}")

if trip["markers"]:
    st.subheader("🗺️ Trip map")
    fmap = folium.Map()
    for name, lat, lon in trip["markers"]:
        folium.Marker([lat, lon], tooltip=name).add_to(fmap)
    lats, lons = [x[1] for x in trip["markers"]], [x[2] for x in trip["markers"]]
    fmap.fit_bounds([[min(lats) - .05, min(lons) - .05], [max(lats) + .05, max(lons) + .05]])
    st_folium(fmap, height=380, use_container_width=True, returned_objects=[])
    st.caption("Marker positions are approximate. Confirm them before travelling.")
