from html import escape

import folium
from folium.plugins import Fullscreen
import streamlit as st
from streamlit_folium import st_folium
from agent import run_agent

MODEL = "gemini-3.5-flash-lite"

st.set_page_config(page_title="TravelMate AI", page_icon="🧭", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700&display=swap');
.stApp{background:linear-gradient(160deg,#e3f6f5,#f7fbff 45%,#fff3e0);background-attachment:fixed}
[data-testid="stHeader"],[data-testid="stBottom"]>div,[data-testid="stBottomBlockContainer"]{background:transparent}
.block-container{max-width:860px}
.stApp,.stApp p,.stApp li,.stApp label,.stApp td,.stApp th,.stApp strong,.stApp h1,.stApp h2,.stApp h3,.stApp h4{color:#111!important}
h1,h2,h3{font-family:'Bricolage Grotesque',sans-serif}
.stApp code,.stApp pre{color:#111!important;background:#eef2f3!important}
[data-testid="stChatMessage"]{background:#fff;border:1px solid #d5e5e3;border-radius:16px;padding:16px}
.stButton button{background:#fff;border:1px solid #bcdcd8;border-radius:12px;width:100%;padding:10px}
.stButton button:hover{border-color:#0f6e66;background:#d9f2ef}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#d5f0ec,#fdf0da)}
.stApp .brand{background:linear-gradient(135deg,#0b4f4a,#13877c);border-radius:18px;padding:20px;margin-bottom:12px}
.stApp .brand *{color:#fff!important}
.brand b{font:700 1.5rem 'Bricolage Grotesque',sans-serif;display:block}
.trip{background:#fff;border-left:5px solid #e8a33d;border-radius:12px;padding:12px 14px}
[data-testid="stChatInput"],[data-testid="stChatInput"] div{background:#fff!important}
[data-testid="stChatInput"] textarea{color:#111!important;-webkit-text-fill-color:#111;caret-color:#111}
[data-testid="stChatInput"] textarea::placeholder{color:#666!important;-webkit-text-fill-color:#666}
iframe[title="streamlit_folium.st_folium"]{border-radius:18px;box-shadow:0 8px 24px rgba(11,79,74,.2)}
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

trip = st.session_state.trip
prompt = st.chat_input("Where would you like to go?")

with st.sidebar:
    st.markdown('<div class="brand"><b>🧭 TravelMate AI</b><span>Your intelligent travel planner</span></div>',
                unsafe_allow_html=True)
    st.button("➕ New chat", on_click=reset)
    st.markdown("#### Quick ideas")
    for label, text in [("🏔️ Hunza trip", "Plan a 5-day trip to Hunza."),
                        ("🕌 Lahore history", "Find historical places to visit in Lahore."),
                        ("🌦️ Murree weather", "What is the weather in Murree this week?")]:
        if st.button(label):
            prompt = text
    st.markdown("#### Your trip")
    plan = trip["itinerary"]
    if plan:
        budget = f"PKR {plan['budget_pkr']:,}" if plan["budget_pkr"] else "Not set"
        card = f"📍 <b>{escape(plan['destination'])}</b><br>🗓️ {len(plan['plan'])} days<br>💰 {budget}"
    else:
        card = "No trip yet. Ask me to plan one."
    st.markdown(f'<div class="trip">{card}</div>', unsafe_allow_html=True)

if not st.session_state.messages:
    st.title("Where to next?")
    st.write("Plan a trip, check the weather or find places worth visiting.")
    for text in ["Plan a 3-day trip to Islamabad with 25,000 PKR. I like history and nature.",
                 "What is the weather in Murree this week?",
                 "Find historical places to visit in Lahore."]:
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
            st.error(f"The request failed. Check your key, model and connection. Details: {str(e).replace(gemini_key, '***')}")

if trip["markers"]:
    st.subheader("🗺️ Trip map")
    points = [[lat, lon] for _, lat, lon in trip["markers"]]
    fmap = folium.Map(location=points[0], zoom_start=12, tiles="OpenStreetMap")
    Fullscreen().add_to(fmap)

    if len(points) > 1:
        folium.PolyLine(points, color="#d9480f", weight=4, dash_array="8 8").add_to(fmap)

    for number, (name, lat, lon) in enumerate(trip["markers"], 1):
        label = f'<span style="font:700 14px sans-serif;color:#111">{number}. {escape(name)}</span>'
        folium.Marker(
            [lat, lon],
            tooltip=folium.Tooltip(label, permanent=True, direction="right"),
            popup=folium.Popup(label, max_width=250),
            icon=folium.Icon(color="red", icon="info-sign"),
        ).add_to(fmap)

    if len(points) > 1:
        lats, lons = zip(*points)
        fmap.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(60, 60))

    st_folium(fmap, height=520, use_container_width=True, returned_objects=[])

    st.markdown("#### 📍 Places on this map")
    for number, (name, lat, lon) in enumerate(trip["markers"], 1):
        link = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
        st.markdown(f"**{number}. {name}** ([open in Google Maps]({link}))")

    st.caption("Pin positions are approximate. Dashed lines are not road routes.")
