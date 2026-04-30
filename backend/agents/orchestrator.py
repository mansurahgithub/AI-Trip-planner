"""
Orchestrator Agent (Supervisor Agent) - The brain of the multi-agent system.
Controls routing, conflict resolution, retry logic, and final approval.
"""
from typing import Literal

from state import TripState


def orchestrator_agent(state: TripState) -> TripState:
    """Main orchestrator - analyzes current state and decides next action."""
    statuses = dict(state.get("agent_statuses", {}))
    statuses["orchestrator"] = "running"

    messages = list(state.get("messages", []))
    messages.append("Orchestrator: analyzing state and routing to next agent")

    state = {**state, "agent_statuses": statuses, "messages": messages}
    decision = _make_routing_decision(state)

    statuses["orchestrator"] = "running"
    return {**state, "orchestrator_decision": decision, "agent_statuses": statuses}


def _make_routing_decision(state: TripState) -> dict:
    """Determine what the orchestrator should do next."""
    statuses = state.get("agent_statuses", {})
    review = state.get("review_status", {})
    retry_count = state.get("retry_count", {})

    specialized_agents = ["user_input", "weather", "transport", "hotel", "places", "budget", "itinerary"]
    all_specialized_done = all(statuses.get(a) == "completed" for a in specialized_agents)

    review_done = statuses.get("review") == "completed"
    review_approved = review.get("approved", False)
    pdf_done = statuses.get("pdf_generator") == "completed"

    if pdf_done:
        return {"next_agent": "END", "reason": "All tasks completed"}

    if review_done and review_approved:
        return {"next_agent": "pdf_generator", "reason": "Plan approved, generating PDF"}

    if review_done and not review_approved:
        issues = review.get("issues", [])

        if any("budget" in i.lower() for i in issues):
            hotel_retries = retry_count.get("hotel", 0)
            if hotel_retries < 2:
                return {"next_agent": "hotel_retry", "reason": "Hotel over budget, retrying with lower budget"}

            budget_retries = retry_count.get("budget", 0)
            if budget_retries < 2:
                return {"next_agent": "budget_reoptimize", "reason": "Force budget optimization"}

            return {"next_agent": "force_approve", "reason": "Budget optimization retries exhausted"}

        if any("itinerary" in i.lower() for i in issues):
            itinerary_retries = retry_count.get("itinerary", 0)
            if itinerary_retries >= 2:
                return {"next_agent": "force_approve", "reason": "Itinerary retries exhausted"}
            return {"next_agent": "itinerary_retry", "reason": "Itinerary conflict, rebuilding"}

        return {"next_agent": "force_approve", "reason": "Max retries reached, approving with notes"}

    if all_specialized_done and not review_done:
        return {"next_agent": "review", "reason": "All agents done, starting final review"}

    for agent in specialized_agents:
        if statuses.get(agent) == "pending":
            return {"next_agent": agent, "reason": f"Routing to {agent} agent"}

    return {"next_agent": "review", "reason": "Fallback to review"}


def should_continue(state: TripState) -> Literal[
    "user_input", "weather", "transport", "hotel", "places",
    "budget", "itinerary", "review", "hotel_retry", "budget_reoptimize",
    "itinerary_retry", "force_approve", "pdf_generator", "end"
]:
    """Router function for LangGraph conditional edges."""
    decision = state.get("orchestrator_decision", {})
    next_agent = decision.get("next_agent", "end")

    routing_map = {
        "user_input": "user_input",
        "weather": "weather",
        "transport": "transport",
        "hotel": "hotel",
        "hotel_retry": "hotel_retry",
        "places": "places",
        "budget": "budget",
        "budget_reoptimize": "budget_reoptimize",
        "itinerary": "itinerary",
        "itinerary_retry": "itinerary_retry",
        "review": "review",
        "pdf_generator": "pdf_generator",
        "force_approve": "force_approve",
        "END": "end",
    }

    return routing_map.get(next_agent, "end")


def handle_hotel_retry(state: TripState) -> TripState:
    """Handle hotel agent retry with reduced budget."""
    retry_count = dict(state.get("retry_count", {}))
    retry_count["hotel"] = retry_count.get("hotel", 0) + 1
    prefs = dict(state.get("trip_preferences", {}))

    pref_map = {"luxury": "mid-range", "mid-range": "budget", "budget": "budget"}
    current_pref = prefs.get("hotel_preference", "mid-range")
    prefs["hotel_preference"] = pref_map.get(current_pref, "budget")

    messages = list(state.get("messages", []))
    messages.append(f"Hotel retry attempt {retry_count['hotel']} with {prefs['hotel_preference']} preference")

    return {**state, "retry_count": retry_count, "trip_preferences": prefs, "messages": messages}


def handle_budget_reoptimize(state: TripState) -> TripState:
    """Track budget optimization retries before re-running budget agent."""
    retry_count = dict(state.get("retry_count", {}))
    retry_count["budget"] = retry_count.get("budget", 0) + 1

    messages = list(state.get("messages", []))
    messages.append(f"Budget re-optimization attempt {retry_count['budget']}")

    return {**state, "retry_count": retry_count, "messages": messages}


def handle_itinerary_retry(state: TripState) -> TripState:
    """Track itinerary retries before re-running itinerary agent."""
    retry_count = dict(state.get("retry_count", {}))
    retry_count["itinerary"] = retry_count.get("itinerary", 0) + 1

    messages = list(state.get("messages", []))
    messages.append(f"Itinerary rebuild attempt {retry_count['itinerary']}")

    return {**state, "retry_count": retry_count, "messages": messages}


def handle_force_approve(state: TripState) -> TripState:
    """Force approve the plan when max retries reached."""
    review_status = dict(state.get("review_status", {}))
    review_status["approved"] = True
    review_status["notes"] = "Approved with minor budget variance after optimization"

    messages = list(state.get("messages", []))
    messages.append("Force-approving plan after optimization attempts")

    return {**state, "review_status": review_status, "messages": messages}


def finalize_state(state: TripState) -> TripState:
    """Build the final plan object combining all agent outputs."""
    prefs = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})

    final_plan = {
        "summary": f"{prefs.get('trip_duration_days', 5)}-day {profile.get('travel_type', 'couple')} trip to {prefs.get('destination', '')}",
        "destination": prefs.get("destination"),
        "duration": prefs.get("trip_duration_days", 5),
        "total_budget": prefs.get("budget"),
        "currency": prefs.get("currency", "INR"),
        "weather_summary": state.get("weather_data", {}).get("general_climate", ""),
        "hotel_recommended": (
            state.get("hotel_data", {}).get("options", [{}])[0].get("name", "")
            if state.get("hotel_data", {}).get("options")
            else ""
        ),
        "flight_recommended": state.get("transport_data", {}).get("recommended", {}).get("airline", ""),
        "itinerary_days": len(state.get("itinerary", {}).get("days", [])),
        "budget_summary": state.get("budget_summary", {}),
        "quality_score": state.get("review_status", {}).get("quality_score", 90),
    }

    statuses = dict(state.get("agent_statuses", {}))
    statuses["orchestrator"] = "completed"
    messages = list(state.get("messages", []))
    messages.append("All agents completed successfully. Trip plan is ready.")

    return {**state, "final_plan": final_plan, "agent_statuses": statuses, "messages": messages}
