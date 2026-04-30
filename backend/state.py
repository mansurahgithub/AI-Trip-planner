from typing import Any, Dict, List, Optional, TypedDict
from enum import Enum


class AgentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class TripState(TypedDict, total=False):
    # Core inputs
    session_id: str
    user_profile: Dict[str, Any]
    trip_preferences: Dict[str, Any]

    # Agent outputs
    weather_data: Dict[str, Any]
    hotel_data: Dict[str, Any]
    transport_data: Dict[str, Any]
    places_data: Dict[str, Any]
    budget_summary: Dict[str, Any]
    itinerary: Dict[str, Any]

    # Control
    review_status: Dict[str, Any]
    pdf_status: Dict[str, Any]
    orchestrator_decision: Dict[str, Any]

    # Progress tracking
    agent_statuses: Dict[str, str]
    messages: List[str]
    retry_count: Dict[str, int]
    errors: Dict[str, str]

    # Final
    final_plan: Dict[str, Any]
    pdf_path: Optional[str]


def initial_state(session_id: str, trip_data: Dict[str, Any]) -> TripState:
    return TripState(
        session_id=session_id,
        user_profile={
            "name": trip_data.get("traveler_name", "Traveler"),
            "email": trip_data.get("email", ""),
            "travel_type": trip_data.get("travel_type", "couple"),
            "num_travelers": trip_data.get("num_travelers", 2),
        },
        trip_preferences={
            "source": trip_data.get("source", ""),
            "destination": trip_data.get("destination", ""),
            "start_date": trip_data.get("start_date", ""),
            "end_date": trip_data.get("end_date", ""),
            "budget": trip_data.get("budget", 30000),
            "currency": trip_data.get("currency", "INR"),
            "hotel_preference": trip_data.get("hotel_preference", "mid-range"),
            "food_preference": trip_data.get("food_preference", "local cuisine"),
            "transport_preference": trip_data.get("transport_preference", "flight"),
            "places_of_interest": trip_data.get("places_of_interest", []),
            "special_requests": trip_data.get("special_requests", ""),
        },
        weather_data={},
        hotel_data={},
        transport_data={},
        places_data={},
        budget_summary={},
        itinerary={},
        review_status={"approved": False, "issues": []},
        pdf_status={"generated": False, "path": None},
        orchestrator_decision={"next_agent": "user_input", "retry": False},
        agent_statuses={
            "orchestrator": "pending",
            "user_input": "pending",
            "weather": "pending",
            "transport": "pending",
            "hotel": "pending",
            "places": "pending",
            "budget": "pending",
            "itinerary": "pending",
            "review": "pending",
            "pdf_generator": "pending",
        },
        messages=[],
        retry_count={},
        errors={},
        final_plan={},
        pdf_path=None,
    )
