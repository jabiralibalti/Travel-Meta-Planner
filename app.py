import folium
import streamlit as st
from streamlit_folium import st_folium
from agent import run_agent

st.set_page_config(page_title="TravelMate AI", page_icon="🧭", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700&display=swap');
h1,h2,h3{font-family:'Bricolage Grotesque',sans-serif;color:#12312f}
.block-container{max-width:860px}
[data-testid="stSidebar"]{border-right:4px solid #e8a33d}
[data-testid="stChatMessage"]{background:#fff;border:1px solid #dce7e4;border-radius:14px}
.stButton button{border-radius:10px;width:100%}
</style>""", unsafe_allow_html=True)


def reset():
    st.session_state.messages = []
    st.session_state.trip = {"itinerary": None, "markers": [], "used": []}


if "messages" not in st.session_state:
    reset()

with st.sidebar:
    st.title("🧭 TravelMate AI")
    st.caption("Your intelligent travel planning agent")
    st.button("New chat", on_click=reset)
    st.subheader("API configuration")
    gemini_key = st.text_input("Gemini API key", type="password")
    tavily_key = st.text_input("Tavily API key", type="password")
    model = st.selectbox("Gemini model", ["gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"])
    st.caption("Keys are held only for this session and are not saved to disk.")

trip = st.session_state.trip
prompt = st.chat_input("Where would you like to go?")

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
        st.warning("Enter your Gemini API key in the sidebar, then send your message again.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        trip["used"] = []
        try:
            with st.spinner("Planning your trip…"):
                reply = run_agent(st.session_state.messages, trip, gemini_key, tavily_key, model)
            st.session_state.messages.append(
                {"role": "assistant", "content": reply, "tools": list(dict.fromkeys(trip["used"]))})
            st.rerun()
        except Exception as e:
            st.session_state.messages.pop()
            st.error(f"The request failed. Check your key, model and connection. Details: {str(e).replace(gemini_key, '***')}")

if trip["markers"]:
    st.subheader("Trip map")
    fmap = folium.Map()
    for name, lat, lon in trip["markers"]:
        folium.Marker([lat, lon], tooltip=name).add_to(fmap)
    lats, lons = [x[1] for x in trip["markers"]], [x[2] for x in trip["markers"]]
    fmap.fit_bounds([[min(lats) - .05, min(lons) - .05], [max(lats) + .05, max(lons) + .05]])
    st_folium(fmap, height=380, use_container_width=True, returned_objects=[])
    st.caption("Marker positions are approximate. Confirm them before travelling.")
