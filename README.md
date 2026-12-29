# TravelMate AI

## Run (Python 3.12)
    python -m venv venv
    venv\Scripts\activate        # Linux/macOS: source venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

Enter your keys in the sidebar: Gemini (aistudio.google.com) and Tavily (tavily.com).
Open-Meteo needs no key (non-commercial use).

## How it works
app.py (UI, session memory) → agent.py (one CrewAI agent + Gemini) → tools.py (search, weather, itinerary).
Memory: the last 10 messages and the latest itinerary, cleared by New chat.
