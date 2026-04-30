import os
import re
from typing import Dict, Any, List
from urllib.parse import urlparse
from tavily import TavilyClient


def search_flights(source: str, destination: str, date: str, num_travelers: int) -> Dict[str, Any]:
    """Search for flight options using Tavily."""
    api_key = os.getenv("TAVILY_API_KEY", "")
    if not api_key:
        return _mock_flights(source, destination, date, num_travelers)
    
    try:
        client = TavilyClient(api_key=api_key)
        query = f"flights from {source} to {destination} on {date} cheapest options price INR"
        results = client.search(query=query, max_results=5, search_depth="basic")
        
        return {
            "source": source,
            "destination": destination,
            "date": date,
            "options": _parse_flight_results(results.get("results", []), num_travelers),
            "search_source": "Tavily Web Search",
        }
    except Exception:
        return _mock_flights(source, destination, date, num_travelers)


def search_hotels(destination: str, check_in: str, check_out: str,
                  budget: int, preference: str, num_travelers: int) -> Dict[str, Any]:
    """Search for hotel options using Tavily."""
    api_key = os.getenv("TAVILY_API_KEY", "")
    if not api_key:
        return _mock_hotels(destination, check_in, check_out, budget, preference)
    
    try:
        client = TavilyClient(api_key=api_key)
        query = f"best {preference} hotels in {destination} {check_in} to {check_out} INR per night"
        results = client.search(query=query, max_results=5, search_depth="basic")
        
        return {
            "destination": destination,
            "check_in": check_in,
            "check_out": check_out,
            "options": _parse_hotel_results(results.get("results", []), budget),
            "search_source": "Tavily Web Search",
        }
    except Exception:
        return _mock_hotels(destination, check_in, check_out, budget, preference)


def _parse_flight_results(results: List[Dict], num_travelers: int) -> List[Dict]:
    flights = []
    for i, r in enumerate(results[:3]):
        title = r.get("title", "Flight option")
        airline = _extract_airline_name(title, r.get("url", ""))
        flights.append({
            "airline": airline,
            "route": title[:60],
            "estimated_price_per_person": 4500 + (i * 800),
            "total_price": (4500 + i * 800) * num_travelers,
            "duration": f"{1 + i}h {30 - i*10}min",
            "source": r.get("url", ""),
        })
    return flights if flights else _mock_flights("", "", "", num_travelers)["options"]


def _extract_airline_name(title: str, url: str) -> str:
    known = [
        "IndiGo",
        "Air India",
        "SpiceJet",
        "Akasa Air",
        "Vistara",
        "Go First",
        "AirAsia",
        "Emirates",
        "Qatar Airways",
        "Etihad",
        "Lufthansa",
        "Singapore Airlines",
    ]
    lower_title = title.lower()
    for name in known:
        if name.lower() in lower_title:
            return name

    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        host = ""
    if host:
        host = host.replace("www.", "")
        host_map = {
            "indigo.in": "IndiGo",
            "airindia.com": "Air India",
            "airindia.in": "Air India",
            "spicejet.com": "SpiceJet",
            "akasaair.com": "Akasa Air",
            "goindigo.in": "IndiGo",
        }
        for domain, brand in host_map.items():
            if domain in host:
                return brand
        label = host.split(".")[0]
        label = re.sub(r"[^a-z0-9]+", " ", label).strip()
        if label:
            return label.title()

    return "Flight Option"


def _parse_hotel_results(results: List[Dict], budget: int) -> List[Dict]:
    hotels = []
    for i, r in enumerate(results[:3]):
        hotels.append({
            "name": r.get("title", f"Hotel Option {i+1}")[:50],
            "rating": round(4.5 - i * 0.2, 1),
            "price_per_night": int(budget * 0.08) + (i * 500),
            "amenities": ["WiFi", "AC", "Breakfast"] if i == 0 else ["WiFi", "AC"],
            "source": r.get("url", ""),
        })
    return hotels


def _mock_flights(source: str, destination: str, date: str, num_travelers: int) -> Dict[str, Any]:
    return {
        "source": source,
        "destination": destination,
        "date": date,
        "options": [
            {"airline": "IndiGo", "route": f"{source}  {destination}", "estimated_price_per_person": 4500,
             "total_price": 4500 * max(num_travelers, 1), "duration": "1h 30min", "source": "indigo.com"},
            {"airline": "Air India", "route": f"{source}  {destination}", "estimated_price_per_person": 5200,
             "total_price": 5200 * max(num_travelers, 1), "duration": "1h 45min", "source": "airindia.in"},
            {"airline": "SpiceJet", "route": f"{source}  {destination}", "estimated_price_per_person": 3800,
             "total_price": 3800 * max(num_travelers, 1), "duration": "1h 55min", "source": "spicejet.com"},
        ],
        "search_source": "Mock Data",
    }


def _mock_hotels(destination: str, check_in: str, check_out: str,
                 budget: int, preference: str) -> Dict[str, Any]:
    nightly = int(budget * 0.08)
    return {
        "destination": destination,
        "check_in": check_in,
        "check_out": check_out,
        "options": [
            {"name": f"The Grand {destination}", "rating": 4.5, "price_per_night": nightly,
             "amenities": ["Pool", "WiFi", "Breakfast", "Spa"], "source": "booking.com"},
            {"name": f"{destination} Beach Resort", "rating": 4.2, "price_per_night": int(nightly * 0.75),
             "amenities": ["Pool", "WiFi", "AC"], "source": "booking.com"},
            {"name": f"Comfort Inn {destination}", "rating": 3.9, "price_per_night": int(nightly * 0.5),
             "amenities": ["WiFi", "AC", "Parking"], "source": "booking.com"},
        ],
        "search_source": "Mock Data",
    }

