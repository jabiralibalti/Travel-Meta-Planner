import json
import requests
from crewai.tools import tool
from tavily import TavilyClient


def build_tools(tavily_key: str, state: dict):
    """Tools are built per request so API keys stay in the user's own session."""

    @tool("destination_search")
    def destination_search(query: str) -> str:
        """Search the web for attractions, historical places, restaurants and travel information. Returns summaries with source URLs."""
        state["used"].append("Destination search")
        if not tavily_key:
            return "Search unavailable: no Tavily API key was entered."
        try:
            res = TavilyClient(api_key=tavily_key).search(query, max_results=5)
            return json.dumps([{"title": r["title"], "url": r["url"], "summary": r["content"][:600]}
                               for r in res["results"]])
        except Exception as e:
            return f"Search failed: {e}"

    @tool("weather_checker")
    def weather_checker(city: str) -> str:
        """Get current weather and the 7-day forecast for a city. Pass only the city name."""
        state["used"].append("Weather")
        try:
            geo = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                               params={"name": city, "count": 1}, timeout=15)
            geo.raise_for_status()
            found = geo.json().get("results")
            if not found:
                return f"No location found for {city}."
            p = found[0]
            w = requests.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
                "latitude": p["latitude"], "longitude": p["longitude"], "timezone": "auto",
                "current": "temperature_2m,weather_code,precipitation,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
            w.raise_for_status()
            data = w.json()
            state["markers"] = [(f"{p['name']}, {p.get('country', '')}", p["latitude"], p["longitude"])]
            return json.dumps({"place": p["name"], "country": p.get("country"),
                               "current": data["current"], "daily": data["daily"],
                               "note": "weather_code uses WMO codes; temperatures are Celsius."})
        except (requests.RequestException, KeyError, ValueError) as e:
            return f"Weather lookup failed: {e}"

    @tool("itinerary_generator")
    def itinerary_generator(destination: str, days: int, budget_pkr: int, interests: str, places: str) -> str:
        """Create or revise a multi-day plan. places: entries in practical visiting order, separated by ';', each as name|latitude|longitude. budget_pkr: 0 if unknown. To modify a plan, send the complete updated values."""
        state["used"].append("Itinerary")
        stops, markers = [], []
        for item in filter(None, (x.strip() for x in places.split(";"))):
            parts = item.split("|")
            stops.append(parts[0].strip())
            try:
                markers.append((parts[0].strip(), float(parts[1]), float(parts[2])))
            except (IndexError, ValueError):
                pass
        days = max(1, min(days, 30))
        size, extra = divmod(len(stops), days)
        plan, i = [], 0
        for d in range(days):
            n = size + (d < extra)
            plan.append({"day": d + 1, "stops": stops[i:i + n]})
            i += n
        shares = {"stay": .40, "food": .25, "transport": .20, "tickets": .05, "buffer": .10}
        result = {"destination": destination, "interests": interests, "plan": plan,
                  "budget_pkr": budget_pkr or None,
                  "estimated_split_pkr": {k: round(budget_pkr * v) for k, v in shares.items()} if budget_pkr else None,
                  "warning": "Budget split is a rule of thumb, not verified prices."}
        state["itinerary"] = result
        if markers:
            state["markers"] = markers
        return json.dumps(result)

    return [destination_search, weather_checker, itinerary_generator]
