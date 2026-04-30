"""
All specialized agents for the Multi-Agent Trip Planner.
Each agent receives TripState and returns updated TripState.
"""
import json
from typing import Any, Dict
from langchain_core.messages import HumanMessage, SystemMessage

from state import TripState
from llm_config import get_llm
from tools.weather_tool import get_weather_forecast
from tools.search_tool import search_flights, search_hotels
from tools.places_tool import get_places_of_interest
from memory.faiss_memory import get_memory_system


def _update_status(state: TripState, agent: str, status: str) -> TripState:
    statuses = dict(state.get("agent_statuses", {}))
    statuses[agent] = status
    return {**state, "agent_statuses": statuses}


def _add_message(state: TripState, msg: str) -> TripState:
    messages = list(state.get("messages", []))
    messages.append(msg)
    return {**state, "messages": messages}


#  1. User Input Agent 

def user_input_agent(state: TripState) -> TripState:
    state = _update_status(state, "user_input", "running")
    state = _add_message(state, " User Input Agent: Validating and enriching trip requirements...")
    
    llm = get_llm()
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    
    prompt = f"""You are a travel requirements analyst. Analyze and enrich the following trip request.

Trip Details:
- From: {prefs.get('source')}  To: {prefs.get('destination')}
- Dates: {prefs.get('start_date')} to {prefs.get('end_date')}
- Budget: {prefs.get('currency', 'INR')} {prefs.get('budget')}
- Travelers: {profile.get('num_travelers')} ({profile.get('travel_type')})
- Hotel: {prefs.get('hotel_preference')} | Food: {prefs.get('food_preference')}
- Transport: {prefs.get('transport_preference')}
- Interests: {prefs.get('places_of_interest')}
- Special: {prefs.get('special_requests')}

Respond ONLY with a valid JSON object:
{{
  "validated": true,
  "trip_duration_days": <number>,
  "budget_per_day": <number>,
  "budget_category": "<budget|mid-range|luxury>",
  "enriched_interests": ["<list of specific interests>"],
  "key_requirements": ["<important requirements>"],
  "travel_season": "<peak|off-peak|shoulder>",
  "suggested_focus": "<main theme of trip>"
}}"""
    
    try:
        resp = llm.invoke([HumanMessage(content=prompt)])
        text = resp.content.strip()
        if "```" in text:
            text = text.split("```")[1].replace("json", "").strip()
        enriched = json.loads(text)
    except Exception:
        from datetime import datetime, date
        try:
            d1 = datetime.strptime(prefs.get('start_date', '2024-01-01'), '%Y-%m-%d').date()
            d2 = datetime.strptime(prefs.get('end_date', '2024-01-06'), '%Y-%m-%d').date()
            days = max((d2 - d1).days, 1)
        except Exception:
            days = 5
        enriched = {
            "validated": True,
            "trip_duration_days": days,
            "budget_per_day": int(prefs.get("budget", 30000)) // days,
            "budget_category": "mid-range",
            "enriched_interests": prefs.get("places_of_interest", ["sightseeing", "food"]),
            "key_requirements": [prefs.get("transport_preference", "flight")],
            "travel_season": "peak",
            "suggested_focus": f"{profile.get('travel_type', 'couple')} vacation",
        }
    
    state = {**state, "trip_preferences": {**prefs, **enriched}}
    state = _update_status(state, "user_input", "completed")
    state = _add_message(state, f" User Input Agent: Trip validated  {enriched.get('trip_duration_days')} days, {enriched.get('budget_category')} budget")
    return state


#  2. Weather Agent 

def weather_agent(state: TripState) -> TripState:
    state = _update_status(state, "weather", "running")
    state = _add_message(state, " Weather Agent: Fetching forecast data...")
    
    prefs = state.get("trip_preferences", {})
    weather = get_weather_forecast(
        destination=prefs.get("destination", ""),
        start_date=prefs.get("start_date", ""),
        end_date=prefs.get("end_date", ""),
    )
    
    state = {**state, "weather_data": weather}
    state = _update_status(state, "weather", "completed")
    state = _add_message(state, f" Weather Agent: {weather.get('general_climate', 'Forecast ready')}")
    return state


#  3. Transport Agent 

def transport_agent(state: TripState) -> TripState:
    state = _update_status(state, "transport", "running")
    state = _add_message(state, " Transport Agent: Searching flights and routes...")
    
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    
    flights = search_flights(
        source=prefs.get("source", ""),
        destination=prefs.get("destination", ""),
        date=prefs.get("start_date", ""),
        num_travelers=profile.get("num_travelers", 2),
    )
    
    return_flights = search_flights(
        source=prefs.get("destination", ""),
        destination=prefs.get("source", ""),
        date=prefs.get("end_date", ""),
        num_travelers=profile.get("num_travelers", 2),
    )
    
    transport_data = {
        "outbound": flights,
        "return": return_flights,
        "recommended": flights["options"][0] if flights.get("options") else {},
        "local_transport": _get_local_transport(prefs.get("destination", "")),
    }
    
    state = {**state, "transport_data": transport_data}
    state = _update_status(state, "transport", "completed")
    state = _add_message(state, f" Transport Agent: Found {len(flights.get('options', []))} flight options")
    return state


def _get_local_transport(destination: str) -> Dict[str, Any]:
    return {
        "options": ["Auto-rickshaw", "Cab (Ola/Uber)", "Rental bike/scooter", "Local bus"],
        "recommended": "Rental bike/scooter for flexibility",
        "average_daily_cost": 500,
    }


#  4. Hotel Agent 

def hotel_agent(state: TripState) -> TripState:
    state = _update_status(state, "hotel", "running")
    state = _add_message(state, " Hotel Agent: Finding best accommodations...")
    
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    budget = prefs.get("budget", 30000)
    
    hotels = search_hotels(
        destination=prefs.get("destination", ""),
        check_in=prefs.get("start_date", ""),
        check_out=prefs.get("end_date", ""),
        budget=budget,
        preference=prefs.get("hotel_preference", "mid-range"),
        num_travelers=profile.get("num_travelers", 2),
    )
    
    # Budget validation
    days = prefs.get("trip_duration_days", 5)
    recommended = hotels["options"][0] if hotels.get("options") else {}
    hotel_total = recommended.get("price_per_night", 0) * days
    budget_allocated = budget * 0.4  # 40% for hotel
    
    hotels["budget_check"] = {
        "allocated": budget_allocated,
        "estimated_total": hotel_total,
        "within_budget": hotel_total <= budget_allocated,
    }
    
    state = {**state, "hotel_data": hotels}
    state = _update_status(state, "hotel", "completed")
    state = _add_message(state, f" Hotel Agent: {'Within budget ' if hotels['budget_check']['within_budget'] else 'Over budget  flagged for optimization'}")
    return state


#  5. Places Explorer Agent 

def places_agent(state: TripState) -> TripState:
    state = _update_status(state, "places", "running")
    state = _add_message(state, " Places Explorer Agent: Discovering attractions...")
    
    prefs = state.get("trip_preferences", {})
    interests = prefs.get("enriched_interests", prefs.get("places_of_interest", []))
    
    places = get_places_of_interest(
        destination=prefs.get("destination", ""),
        interests=interests,
    )
    
    state = {**state, "places_data": places}
    state = _update_status(state, "places", "completed")
    state = _add_message(state, f" Places Agent: Found {len(places.get('places', []))} attractions")
    return state


#  6. Budget Agent 

def budget_agent(state: TripState) -> TripState:
    state = _update_status(state, "budget", "running")
    state = _add_message(state, " Budget Agent: Optimizing budget allocation...")
    
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    transport = state.get("transport_data", {})
    hotels = state.get("hotel_data", {})
    
    total_budget = prefs.get("budget", 30000)
    days = prefs.get("trip_duration_days", 5)
    travelers = profile.get("num_travelers", 2)
    
    # Calculate costs
    flight_cost = transport.get("recommended", {}).get("total_price", 0) * 2  # round trip
    hotel_nightly = hotels.get("options", [{}])[0].get("price_per_night", 2000) if hotels.get("options") else 2000
    hotel_cost = hotel_nightly * days
    food_cost = 800 * travelers * days
    transport_local = 500 * days
    activities_cost = 300 * travelers * days
    misc = int(total_budget * 0.05)
    
    total_estimated = flight_cost + hotel_cost + food_cost + transport_local + activities_cost + misc
    savings = total_budget - total_estimated
    
    budget_summary = {
        "total_budget": total_budget,
        "currency": prefs.get("currency", "INR"),
        "breakdown": {
            "flights": {"amount": flight_cost, "percentage": round(flight_cost / total_budget * 100, 1)},
            "hotel": {"amount": hotel_cost, "percentage": round(hotel_cost / total_budget * 100, 1)},
            "food": {"amount": food_cost, "percentage": round(food_cost / total_budget * 100, 1)},
            "local_transport": {"amount": transport_local, "percentage": round(transport_local / total_budget * 100, 1)},
            "activities": {"amount": activities_cost, "percentage": round(activities_cost / total_budget * 100, 1)},
            "miscellaneous": {"amount": misc, "percentage": round(misc / total_budget * 100, 1)},
        },
        "total_estimated": total_estimated,
        "savings": max(savings, 0),
        "over_budget": savings < 0,
        "per_person": round(total_estimated / max(travelers, 1)),
        "per_day": round(total_estimated / max(days, 1)),
        "money_saving_tips": [
            "Book flights 6-8 weeks in advance for best prices",
            f"Consider mid-week travel  flights can be 20-30% cheaper",
            "Use local transport instead of cabs where possible",
            "Try local dhabas/restaurants for authentic + affordable food",
            "Book hotels directly for better rates than OTAs",
        ],
    }
    
    state = {**state, "budget_summary": budget_summary}
    state = _update_status(state, "budget", "completed")
    status = "over budget " if savings < 0 else f"savings of {abs(savings):,}"
    state = _add_message(state, f" Budget Agent: Estimated {total_estimated:,}  {status}")
    return state


#  7. Itinerary Agent 

def itinerary_agent(state: TripState) -> TripState:
    state = _update_status(state, "itinerary", "running")
    state = _add_message(state, " Itinerary Agent: Crafting your personalised day-by-day plan...")

    llm = get_llm(temperature=0.7)
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    places_data = state.get("places_data", {})
    weather = state.get("weather_data", {})
    hotels = state.get("hotel_data", {})

    days = prefs.get("trip_duration_days", 5)
    hotel_name = (hotels.get("options", [{}])[0].get("name", "Your hotel")
                  if hotels.get("options") else "Your hotel")
    weather_summary = weather.get("general_climate", "Pleasant weather")

    # Build a pre-assigned slot map so each day gets UNIQUE places
    slot_map = _build_slot_map(places_data, days)

    # Format the pre-assigned slots for the LLM prompt
    day_assignments = []
    for i in range(days):
        slots = slot_map[i]
        day_assignments.append(
            f"Day {i+1} ({slots['theme'].title()})  "
            f"Morning: {slots['morning']['name']} [{slots['morning']['category']}] | "
            f"Afternoon: {slots['afternoon']['name']} [{slots['afternoon']['category']}] | "
            f"Evening: {slots['evening']['name']} [{slots['evening']['category']}]"
        )

    prompt = f"""You are an expert travel planner. Create a detailed {days}-day itinerary.

Trip Details:
- Destination: {prefs.get('destination')}
- Travel Type: {profile.get('travel_type')} ({profile.get('num_travelers')} travelers)
- Budget: {prefs.get('currency', 'INR')} {prefs.get('budget', 30000)} ({prefs.get('budget_category', 'mid-range')})
- Weather: {weather_summary}
- Hotel: {hotel_name}
- Food preference: {prefs.get('food_preference')}
- Special requests: {prefs.get('special_requests', 'None')}

MANDATORY PLACE ASSIGNMENTS  use EXACTLY these places, one per slot, NO repeats across days:
{chr(10).join(day_assignments)}

RULES:
1. Use the EXACT place name given for each slot  do not substitute or reuse places across days.
2. Each day must have a distinct theme and a unique title (no two days alike).
3. Write a specific, vivid 1-sentence description for each activity (what exactly to do/see there).
4. Give a realistic time, duration, cost estimate, and a practical insider tip per slot.
5. Meal recommendations must be SPECIFIC named restaurants or food types different each day.
6. Day 1 theme is always arrival/orientation; last day is departure/wrap-up.

Respond ONLY with a valid JSON object  no markdown, no extra text:
{{
  "days": [
    {{
      "day": 1,
      "title": "Arrival & First Impressions",
      "theme": "arrival",
      "morning": {{
        "time": "10:00",
        "activity": "<exact place name from assignment>",
        "description": "<specific 1-sentence description>",
        "duration": "2 hours",
        "cost_estimate": 400,
        "tips": "<practical insider tip>"
      }},
      "afternoon": {{
        "time": "14:00",
        "activity": "<exact place name from assignment>",
        "description": "<specific 1-sentence description>",
        "duration": "2.5 hours",
        "cost_estimate": 700,
        "tips": "<practical insider tip>"
      }},
      "evening": {{
        "time": "18:30",
        "activity": "<exact place name from assignment>",
        "description": "<specific 1-sentence description>",
        "duration": "2 hours",
        "cost_estimate": 500,
        "tips": "<practical insider tip>"
      }},
      "meals": {{
        "breakfast": "<specific named caf or food>",
        "lunch": "<specific named restaurant or dish>",
        "dinner": "<specific named restaurant or dish>"
      }},
      "daily_budget": 3000
    }}
  ],
  "highlights": ["<unique highlight 1>", "<unique highlight 2>", "<unique highlight 3>"],
  "emergency_contacts": {{
    "police": "100",
    "ambulance": "108",
    "tourist_helpline": "1363",
    "local_hospital": "Nearest Government Hospital"
  }},
  "packing_checklist": ["<item 1>", "<item 2>", "<item 3>", "<item 4>", "<item 5>"]
}}

Create exactly {days} unique days. Every day title, theme, activities and meals MUST be different."""

    itinerary = None
    try:
        resp = llm.invoke([HumanMessage(content=prompt)])
        text = resp.content.strip()
        # Strip markdown fences if present
        if "```" in text:
            for part in text.split("```"):
                part = part.strip().lstrip("json").strip()
                if part.startswith("{"):
                    text = part
                    break
        itinerary = json.loads(text)
        # Verify uniqueness  if LLM duplicated activities, rebuild from slot_map
        itinerary = _enforce_uniqueness(itinerary, slot_map, prefs, profile)
    except Exception:
        itinerary = None

    if itinerary is None:
        itinerary = _build_itinerary_from_slots(slot_map, prefs, profile, weather)

    state = {**state, "itinerary": itinerary}
    state = _update_status(state, "itinerary", "completed")
    state = _add_message(state,
        f" Itinerary Agent: {days}-day plan created  "
        f"{len(set(d['morning']['activity'] for d in itinerary['days']))} unique morning activities")
    return state


#  Slot assignment helpers 

def _build_slot_map(places_data: Dict, days: int) -> list:
    """
    Assign unique places to every morning/afternoon/evening slot.
    Uses places_by_category to spread interests across days.
    Falls back to the flat places list if categories are missing.
    """
    by_cat: Dict[str, list] = places_data.get("places_by_category", {})
    all_places: list = places_data.get("places", [])

    # Flatten all places from categories, preserving category order
    ordered: list = []
    seen_names: set = set()
    for cat, entries in by_cat.items():
        for e in entries:
            if e["name"] not in seen_names:
                seen_names.add(e["name"])
                ordered.append(e)

    # Supplement with any places not already in ordered
    for e in all_places:
        if e["name"] not in seen_names:
            seen_names.add(e["name"])
            ordered.append(e)

    # We need days * 3 unique slots
    total_slots = days * 3
    while len(ordered) < total_slots:
        # cycle with suffix to avoid exact name collision
        extra = ordered[len(ordered) % max(len(ordered), 1)]
        ordered.append({**extra, "name": extra["name"] + " (2nd visit)"})

    # Derive themes from the user's actual selected interest categories
    user_categories = list(by_cat.keys())  # e.g. ["wellness", "culture", "shopping"]
    middle_themes = []
    if user_categories:
        for i in range(max(days - 2, 1)):
            middle_themes.append(user_categories[i % len(user_categories)])
    else:
        middle_themes = ["sightseeing"] * max(days - 2, 1)

    if days == 1:
        all_themes = [user_categories[0] if user_categories else "sightseeing"]
    elif days == 2:
        all_themes = ["arrival", user_categories[0] if user_categories else "departure"]
    else:
        all_themes = ["arrival"] + middle_themes[: days - 2] + ["departure"]

    slot_map = []
    idx = 0
    for day_i in range(days):
        theme = all_themes[day_i] if day_i < len(all_themes) else middle_themes[day_i % max(len(middle_themes), 1)]
        slot_map.append({
            "theme": theme,
            "morning":   ordered[idx],
            "afternoon": ordered[idx + 1],
            "evening":   ordered[idx + 2],
        })
        idx += 3

    return slot_map


def _enforce_uniqueness(itinerary: Dict, slot_map: list, prefs: Dict, profile: Dict) -> Dict:
    """
    Check that the LLM output has no repeated activity names across days.
    If duplicates are found, overwrite with the slot_map assignments.
    """
    seen: set = set()
    has_duplicate = False
    for day in itinerary.get("days", []):
        for period in ("morning", "afternoon", "evening"):
            act = day.get(period, {}).get("activity", "")
            if act in seen:
                has_duplicate = True
                break
            seen.add(act)
        if has_duplicate:
            break

    if not has_duplicate:
        return itinerary

    # Overwrite activity names from slot_map while keeping LLM descriptions
    for i, day in enumerate(itinerary.get("days", [])):
        if i >= len(slot_map):
            break
        slots = slot_map[i]
        for period in ("morning", "afternoon", "evening"):
            if period in day and period in slots:
                day[period]["activity"] = slots[period]["name"]
                day[period]["tips"] = (
                    f"Visit {slots[period]['name']}  "
                    + day[period].get("tips", "great experience")
                )
    return itinerary


def _build_itinerary_from_slots(slot_map: list, prefs: Dict, profile: Dict, weather: Dict) -> Dict:
    """
    Pure-Python fallback  builds a fully unique itinerary directly from
    the pre-assigned slot map without any LLM call.
    """
    dest = prefs.get("destination", "your destination")
    currency = prefs.get("currency", "INR")
    budget_per_day = prefs.get("budget", 30000) // max(len(slot_map), 1)
    food_pref = prefs.get("food_preference", "local cuisine")
    travel_type = profile.get("travel_type", "couple")

    # Day-specific meal pools
    breakfast_pool = [
        f"Beachside caf with fresh juice and eggs",
        f"Hotel buffet breakfast",
        f"Local bakery with Goan-style po",
        f"Coconut pancakes at a riverside caf",
        f"Traditional Goan breakfast  poha and chai",
        f"Egg bhurji at the morning market stall",
        f"Idli-sambar at a family-run udupi joint",
    ]
    lunch_pool = [
        f"Fish curry rice at a local shack ({food_pref})",
        f"Prawn balcho thali  classic Goan flavour",
        f"Spice plantation lunch  organic {food_pref}",
        f"Grilled pomfret at Fisherman's Wharf",
        f"Coconut-based Konkani curry at Ritz Classic",
        f"Stuffed mushroom and crab at Martin's Corner",
        f"Masala dosa + filter coffee at Vinayak's",
    ]
    dinner_pool = [
        f"Candlelit beach shack dinner  fresh-caught {food_pref}",
        f"Rooftop restaurant with Mandovi River view",
        f"Live-music seafood dinner at Thalassa",
        f"Authentic Goan sorpotel at a heritage home restaurant",
        f"BBQ night at a beach bonfire shack",
        f"Five-course tasting menu at The Black Sheep Bistro",
        f"Street food crawl  bebinca and local snacks",
    ]

    tips_pool = {
        "morning": [
            "Arrive by 8 AM to beat the crowds and get the best light for photos.",
            "Carry cash  most entry counters don't accept cards.",
            "Wear comfortable walking shoes and light cotton clothes.",
            "Book any tickets online the night before to skip queues.",
            "Go early  midday heat can be intense in this area.",
        ],
        "afternoon": [
            "Keep water and sunscreen handy  afternoon sun is strong.",
            "This spot is great for a 30-minute boat ride as an add-on.",
            "Haggle politely at the market  first price is rarely final.",
            "Rent a scooter (300/day) for maximum flexibility.",
            "The shaded side of the street has the best local stalls.",
        ],
        "evening": [
            "Perfect timing for golden-hour photography  bring your camera.",
            "Book a table in advance; this place fills up quickly after 7 PM.",
            "Catch the sunset from the northern end for the best view.",
            "The night market opens at 6 PM  arrive early for the best stalls.",
            "This area is safest to explore on foot  leave valuables at the hotel.",
        ],
    }

    # Build day titles from the actual theme (derived from user interests)
    def _make_title(day_i: int, theme: str, total_days: int) -> str:
        if day_i == 0:
            return f"Arrival & {theme.title()} Begins"
        if day_i == total_days - 1:
            return f"Final Day  {theme.title()} & Farewell"
        # Title reflects the user-selected interest for that day
        title_map = {
            "wellness":    "Wellness, Spa & Rejuvenation",
            "culture":     "Culture, Art & Local Heritage",
            "shopping":    "Markets, Shopping & Local Crafts",
            "beach":       "Beaches & Coastal Exploration",
            "adventure":   "Adventure & Outdoor Thrills",
            "history":     "History, Forts & Heritage",
            "historical":  "Historical Sites & Architecture",
            "nightlife":   "Nightlife, Music & Entertainment",
            "food":        "Food Tour & Culinary Discovery",
            "food tours":  "Guided Food Tour & Tastings",
            "nature":      "Nature, Parks & Wildlife",
            "wildlife":    "Wildlife & Eco-Tourism",
            "spiritual":   "Temples, Shrines & Spirituality",
            "photography": "Photography & Scenic Viewpoints",
            "sightseeing": "City Sightseeing & Landmarks",
        }
        return title_map.get(theme, f"{theme.title()} Day  Exploration & Discovery")

    day_plans = []
    for i, slots in enumerate(slot_map):
        theme = slots["theme"]
        title = _make_title(i, theme, len(slot_map))

        m_place = slots["morning"]
        a_place = slots["afternoon"]
        e_place = slots["evening"]

        m_tip = tips_pool["morning"][i % len(tips_pool["morning"])]
        a_tip = tips_pool["afternoon"][i % len(tips_pool["afternoon"])]
        e_tip = tips_pool["evening"][i % len(tips_pool["evening"])]

        # Descriptions derived from category
        def _desc(place: Dict, period: str) -> str:
            cat = place.get("category", "attraction")
            name = place["name"]
            templates = {
                "beach":      f"Spend time at {name}  swim, sunbathe, or try {food_pref}-themed beachside bites.",
                "culture":    f"Explore {name} for its art, architecture, and living {dest} heritage.",
                "history":    f"Walk through {name} and soak in centuries of colonial and pre-colonial history.",
                "historical": f"Discover the layered history of {name} with a self-guided tour.",
                "nightlife":  f"Experience {name}'s vibrant {travel_type}-friendly atmosphere and live music.",
                "adventure":  f"Get your adrenaline fix at {name}  one of the best outdoor experiences nearby.",
                "food tours": f"Join a guided tasting session at {name} and sample authentic {food_pref}.",
                "food":       f"Savour the best local {food_pref} at {name}  a must-visit for foodies.",
                "shopping":   f"Browse the stalls at {name} for handicrafts, spices, and unique souvenirs.",
                "wildlife":   f"Spot exotic birds and wildlife at {name} on a peaceful morning walk.",
                "nature":     f"Immerse yourself in the natural beauty of {name}  ideal for photography.",
                "photography":f"Capture sweeping panoramas and golden-hour shots from {name}.",
                "wellness":   f"Rejuvenate with a curated session at {name}, one of the best in the region.",
                "spiritual":  f"Visit {name} for a serene spiritual experience and cultural insight.",
            }
            return templates.get(cat, f"Explore {name} and enjoy the best of what {dest} has to offer.")

        daily_budget = max(budget_per_day, 2000)
        m_cost = int(daily_budget * 0.25)
        a_cost = int(daily_budget * 0.35)
        e_cost = int(daily_budget * 0.25)

        day_plans.append({
            "day": i + 1,
            "title": title,
            "theme": theme,
            "morning": {
                "time": "09:00",
                "activity": m_place["name"],
                "description": _desc(m_place, "morning"),
                "duration": "2.5 hours",
                "cost_estimate": m_cost,
                "tips": m_tip,
            },
            "afternoon": {
                "time": "13:30",
                "activity": a_place["name"],
                "description": _desc(a_place, "afternoon"),
                "duration": "3 hours",
                "cost_estimate": a_cost,
                "tips": a_tip,
            },
            "evening": {
                "time": "18:00",
                "activity": e_place["name"],
                "description": _desc(e_place, "evening"),
                "duration": "2.5 hours",
                "cost_estimate": e_cost,
                "tips": e_tip,
            },
            "meals": {
                "breakfast": breakfast_pool[i % len(breakfast_pool)],
                "lunch":     lunch_pool[i % len(lunch_pool)],
                "dinner":    dinner_pool[i % len(dinner_pool)],
            },
            "daily_budget": daily_budget,
        })

    top_places = [s["morning"]["name"] for s in slot_map[:3]]
    return {
        "days": day_plans,
        "highlights": [f"Visit {p}" for p in top_places],
        "emergency_contacts": {
            "police": "100",
            "ambulance": "108",
            "tourist_helpline": "1363",
            "local_hospital": "Goa Medical College & Hospital, Bambolim",
        },
        "packing_checklist": [
            "Sunscreen SPF 50+", "Light cotton clothes", "Comfortable walking shoes",
            "Waterproof bag for beach", "Camera/GoPro", "Valid ID proof",
            "Travel insurance documents", "Basic medicines", "Portable charger",
            "Reusable water bottle",
        ],
    }


#  8. Final Review Agent 

def final_review_agent(state: TripState) -> TripState:
    state = _update_status(state, "review", "running")
    state = _add_message(state, " Final Review Agent: Validating and quality-checking the plan...")
    
    llm = get_llm()
    prefs = state.get("trip_preferences", {})
    budget_summary = state.get("budget_summary", {})
    itinerary = state.get("itinerary", {})
    hotel_data = state.get("hotel_data", {})
    
    issues = []
    
    # Check budget
    if budget_summary.get("over_budget"):
        overage = abs(budget_summary.get("savings", 0))
        issues.append(f"Budget overage of {overage:,} detected")
    
    # Check hotel budget
    hotel_check = hotel_data.get("budget_check", {})
    if not hotel_check.get("within_budget", True):
        issues.append("Hotel cost exceeds allocated budget")
    
    # Check itinerary completeness
    days = itinerary.get("days", [])
    expected_days = prefs.get("trip_duration_days", 5)
    if len(days) < expected_days:
        issues.append(f"Itinerary incomplete: {len(days)} of {expected_days} days planned")
    
    review_status = {
        "approved": len(issues) == 0,
        "issues": issues,
        "quality_score": max(100 - len(issues) * 15, 60),
        "recommendations": [
            "Plan is comprehensive and well-structured",
            "Budget allocation looks balanced",
            "Activities suit the travel type",
        ] if not issues else [f"Fix: {issue}" for issue in issues],
    }
    
    state = {**state, "review_status": review_status}
    state = _update_status(state, "review", "completed")
    
    if review_status["approved"]:
        state = _add_message(state, f" Review Agent: Plan approved! Quality score: {review_status['quality_score']}/100")
    else:
        state = _add_message(state, f" Review Agent: {len(issues)} issue(s) found  flagging for optimization")
    
    return state
