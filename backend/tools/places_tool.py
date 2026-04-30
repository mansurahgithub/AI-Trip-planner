"""
Places tool  fetches real attractions using Tavily Search API.
Already used by the transport and hotel agents, so no new API key needed.
Env var: TAVILY_API_KEY (same one already in your .env)

Strategy: one Tavily search per interest category, e.g.
  "best beaches to visit in Manali India tourist attractions"
Tavily returns web search results; we parse them via Groq LLM into
structured place entries  same format the rest of the system expects.
"""
import os
import json
import requests
from typing import Dict, Any, List


TAVILY_URL = "https://api.tavily.com/search"


def get_places_of_interest(destination: str, interests: List[str]) -> Dict[str, Any]:
    """
    Fetch real, destination-specific places using Tavily search.
    Falls back to Groq LLM knowledge if Tavily key is missing.

    Returns the same dict shape the rest of the system expects:
    {places[], places_by_category{}, categories[], total_found, source}
    """
    api_key = os.getenv("TAVILY_API_KEY", "").strip()

    if not api_key:
        print(f"[places_tool] TAVILY_API_KEY not set  using LLM fallback for {destination}")
        return _llm_places(destination, interests)

    active_interests = (
        [i.lower().strip() for i in interests if i.strip()]
        if interests
        else ["tourist attractions", "sightseeing", "food", "nature"]
    )

    all_places: List[Dict] = []
    places_by_category: Dict[str, List[Dict]] = {}
    seen_names: set = set()
    api_errors: List[str] = []
    raw_results_per_interest: Dict[str, str] = {}

    #  Step 1: Tavily search per interest 
    for interest in active_interests[:8]:   # cap at 8 searches
        query = f"best {interest} places to visit in {destination} top tourist attractions"

        try:
            resp = requests.post(
                TAVILY_URL,
                json={
                    "api_key": api_key,
                    "query": query,
                    "search_depth": "basic",   # "basic" = faster, cheaper
                    "max_results": 5,
                    "include_answer": True,    # Tavily's own answer summary
                },
                timeout=15,
            )

            if resp.status_code == 401:
                api_errors.append("Tavily API key invalid")
                break
            if resp.status_code == 429:
                api_errors.append("Tavily quota exceeded")
                break
            if resp.status_code != 200:
                api_errors.append(f"{interest}: HTTP {resp.status_code}")
                continue

            data = resp.json()

            # Collect Tavily's answer + top result snippets into one text block
            answer   = data.get("answer", "") or ""
            snippets = " | ".join(
                r.get("content", "")[:300]
                for r in data.get("results", [])[:5]
                if r.get("content")
            )
            combined = f"{answer}\n{snippets}".strip()

            if combined:
                raw_results_per_interest[interest] = combined
            else:
                api_errors.append(f"{interest}: no content in Tavily response")

        except requests.exceptions.Timeout:
            api_errors.append(f"{interest}: Tavily timeout")
        except Exception as e:
            api_errors.append(f"{interest}: {e}")

    if api_errors:
        print(f"[places_tool] Tavily warnings: {api_errors}")

    if not raw_results_per_interest:
        print(f"[places_tool] Tavily returned nothing  using LLM fallback for {destination}")
        result = _llm_places(destination, interests)
        result["api_errors"] = api_errors
        return result

    #  Step 2: Groq parses raw Tavily text  structured place entries 
    parsed = _parse_with_llm(destination, raw_results_per_interest)

    if not parsed:
        print(f"[places_tool] LLM parse failed  using LLM knowledge fallback for {destination}")
        result = _llm_places(destination, interests)
        result["api_errors"] = api_errors
        return result

    #  Step 3: Deduplicate and assemble output 
    for interest, entries in parsed.items():
        places_by_category.setdefault(interest, [])
        for entry in entries:
            name = entry.get("name", "").strip()
            if not name or name in seen_names:
                continue
            seen_names.add(name)
            full_entry = {
                "name":            name,
                "rating":          float(entry.get("rating", 4.0)),
                "address":         entry.get("address", destination),
                "category":        interest,
                "open_now":        True,
                "price_level":     int(entry.get("price_level", 1)),
                "place_id":        f"tavily_{name.lower().replace(' ', '_')[:25]}",
                "types":           [interest],
                "photo_reference": None,
            }
            all_places.append(full_entry)
            places_by_category[interest].append(full_entry)

    if not all_places:
        result = _llm_places(destination, interests)
        result["api_errors"] = api_errors
        return result

    all_places.sort(key=lambda p: p["rating"], reverse=True)
    return {
        "destination":        destination,
        "places":             all_places,
        "places_by_category": places_by_category,
        "categories":         list(places_by_category.keys()),
        "total_found":        len(all_places),
        "source":             "Tavily Search API",
        "api_errors":         api_errors,
    }


def _parse_with_llm(destination: str, raw: Dict[str, str]) -> Dict[str, List[Dict]]:
    """
    Send Tavily's raw search text to Groq and ask it to extract
    structured place entries  name, rating, address, price_level.
    Returns {interest: [entry, ...]} or {} on failure.
    """
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
            temperature=0.1,    # low temp  we want factual extraction, not creativity
        )

        # Build one combined prompt for all interests (saves LLM calls)
        sections = "\n\n".join(
            f"CATEGORY: {interest}\nSEARCH RESULTS:\n{text}"
            for interest, text in raw.items()
        )

        prompt = f"""You are a travel data extraction assistant.
Below are web search results about places to visit in {destination}, grouped by category.
Extract exactly 5 real places per category from the text. Only include places that actually exist in {destination}.

{sections}

Respond ONLY with a valid JSON object  no markdown, no explanation:
{{
  "<category_name>": [
    {{
      "name": "<exact place name>",
      "rating": <float 3.55.0>,
      "address": "<neighbourhood or area>, {destination}",
      "price_level": <0=free, 1=cheap, 2=moderate, 3=expensive>
    }}
  ]
}}

Rules:
- Use only places mentioned in the search results above
- If fewer than 5 places are mentioned for a category, infer well-known real ones for {destination}
- Never use places from other cities
- Return only valid JSON, nothing else"""

        resp = llm.invoke([HumanMessage(content=prompt)])
        text = resp.content.strip()

        # Strip markdown fences if present
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else parts[0]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()

        return json.loads(text)

    except Exception as e:
        print(f"[places_tool] LLM parse error: {e}")
        return {}


def _llm_places(destination: str, interests: List[str]) -> Dict[str, Any]:
    """
    Pure Groq fallback  uses LLM's own knowledge to generate real,
    destination-specific places. No hardcoded city names anywhere.
    """
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
            temperature=0.2,
        )

        active_interests = (
            [i.lower().strip() for i in interests if i.strip()]
            if interests
            else ["sightseeing", "food", "culture", "nature"]
        )

        prompt = f"""You are a travel expert with deep knowledge of destinations worldwide.
Generate a list of real, well-known places to visit in {destination} for these categories: {active_interests}

Give exactly 5 real places per category that actually exist in or near {destination}.

Respond ONLY with valid JSON, no markdown, no explanation:
{{
  "<category>": [
    {{
      "name": "<real place name>",
      "rating": <float 3.5-5.0>,
      "address": "<area/neighbourhood>, {destination}",
      "price_level": <0=free, 1=cheap, 2=moderate, 3=expensive>
    }}
  ]
}}

Rules:
- Only real places that actually exist in {destination}  not generic names
- Never use places from Goa, Delhi, Mumbai or any other city unless {destination} is that city
- Return only valid JSON"""

        resp = llm.invoke([HumanMessage(content=prompt)])
        text = resp.content.strip()

        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else parts[0]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()

        data = json.loads(text)

        all_places: List[Dict] = []
        places_by_category: Dict[str, List[Dict]] = {}
        seen: set = set()

        for interest, entries in data.items():
            places_by_category.setdefault(interest, [])
            for raw in entries:
                name = raw.get("name", "").strip()
                if not name or name in seen:
                    continue
                seen.add(name)
                entry = {
                    "name":            name,
                    "rating":          float(raw.get("rating", 4.0)),
                    "address":         raw.get("address", destination),
                    "category":        interest,
                    "open_now":        True,
                    "price_level":     int(raw.get("price_level", 1)),
                    "place_id":        f"llm_{name.lower().replace(' ', '_')[:25]}",
                    "types":           [interest],
                    "photo_reference": None,
                }
                all_places.append(entry)
                places_by_category[interest].append(entry)

        all_places.sort(key=lambda p: p["rating"], reverse=True)
        return {
            "destination":        destination,
            "places":             all_places,
            "places_by_category": places_by_category,
            "categories":         list(places_by_category.keys()),
            "total_found":        len(all_places),
            "source":             "Groq LLM Knowledge (Tavily API key not set)",
        }

    except Exception as e:
        print(f"[places_tool] LLM fallback failed: {e}  using static generic mock")
        return _static_mock(destination, interests)


def _static_mock(destination: str, interests: List[str]) -> Dict[str, Any]:
    """
    Absolute last resort  generates generic placeholder names using
    the actual destination string. Zero hardcoded city-specific names.
    """
    dest = destination.title()
    active = (
        [i.lower().strip() for i in interests if i.strip()]
        if interests
        else ["sightseeing", "food", "culture", "nature"]
    )

    templates = [
        "Top {interest} Spot in {dest}",
        "{dest} Famous {interest} Area",
        "Historic {interest} of {dest}",
        "{dest} Central {interest} Park",
        "Old {dest} {interest} Quarter",
    ]
    ratings = [4.5, 4.3, 4.2, 4.0, 3.9]

    all_places: List[Dict] = []
    places_by_category: Dict[str, List[Dict]] = {}

    for interest in active:
        places_by_category[interest] = []
        for i, tmpl in enumerate(templates):
            name = tmpl.format(dest=dest, interest=interest.title())
            entry = {
                "name":            name,
                "rating":          ratings[i],
                "address":         f"{dest} area",
                "category":        interest,
                "open_now":        True,
                "price_level":     1,
                "place_id":        f"static_{name.lower().replace(' ', '_')[:25]}",
                "types":           [interest],
                "photo_reference": None,
            }
            all_places.append(entry)
            places_by_category[interest].append(entry)

    all_places.sort(key=lambda p: p["rating"], reverse=True)
    return {
        "destination":        destination,
        "places":             all_places,
        "places_by_category": places_by_category,
        "categories":         list(places_by_category.keys()),
        "total_found":        len(all_places),
        "source":             "Static Mock (all APIs unavailable)",
    }
