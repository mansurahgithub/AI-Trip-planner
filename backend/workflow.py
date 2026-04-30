"""
LangGraph Multi-Agent Workflow
Orchestrates all agents in a directed graph with conditional routing.
"""
from langgraph.graph import StateGraph, END

from state import TripState
from agents.orchestrator import (
    orchestrator_agent, should_continue, handle_hotel_retry,
    handle_budget_reoptimize, handle_itinerary_retry,
    handle_force_approve, finalize_state
)
from agents.specialized_agents import (
    user_input_agent, weather_agent, transport_agent, hotel_agent,
    places_agent, budget_agent, itinerary_agent, final_review_agent
)
from agents.pdf_agent import generate_pdf


def _trace_node(node_name: str, node_fn):
    """Wrap a node with LangSmith tracing if available."""
    try:
        from langsmith import traceable
    except Exception:
        return node_fn

    @traceable(name=f"agent:{node_name}", run_type="chain")
    def wrapped(state):
        return node_fn(state)

    return wrapped


def build_workflow() -> StateGraph:
    """Build and compile the LangGraph multi-agent workflow."""
    
    workflow = StateGraph(TripState)
    
    # Add all nodes
    workflow.add_node("orchestrator", _trace_node("orchestrator", orchestrator_agent))
    workflow.add_node("user_input", _trace_node("user_input", user_input_agent))
    workflow.add_node("weather", _trace_node("weather", weather_agent))
    workflow.add_node("transport", _trace_node("transport", transport_agent))
    workflow.add_node("hotel", _trace_node("hotel", hotel_agent))
    workflow.add_node("places", _trace_node("places", places_agent))
    workflow.add_node("budget", _trace_node("budget", budget_agent))
    workflow.add_node("itinerary_agent", _trace_node("itinerary", itinerary_agent))
    workflow.add_node("review", _trace_node("review", final_review_agent))
    workflow.add_node("hotel_retry", _trace_node("hotel_retry", handle_hotel_retry))
    workflow.add_node("budget_reoptimize", _trace_node("budget_reoptimize", handle_budget_reoptimize))
    workflow.add_node("itinerary_retry", _trace_node("itinerary_retry", handle_itinerary_retry))
    workflow.add_node("force_approve", _trace_node("force_approve", handle_force_approve))
    workflow.add_node("pdf_generator", _trace_node("pdf_generator", generate_pdf))
    workflow.add_node("finalize", _trace_node("finalize", finalize_state))
    
    # Entry point
    workflow.set_entry_point("orchestrator")
    
    # Orchestrator routes to specialized agents
    workflow.add_conditional_edges(
        "orchestrator",
        should_continue,
        {
            "user_input": "user_input",
            "weather": "weather",
            "transport": "transport",
            "hotel": "hotel",
            "places": "places",
            "budget": "budget",
            "itinerary": "itinerary_agent",
            "review": "review",
            "hotel_retry": "hotel_retry",
            "budget_reoptimize": "budget_reoptimize",
            "itinerary_retry": "itinerary_retry",
            "force_approve": "force_approve",
            "pdf_generator": "pdf_generator",
            "end": "finalize",
        }
    )
    
    # All specialized agents route back to orchestrator
    for agent in ["user_input", "weather", "transport", "hotel", "places",
                  "budget", "itinerary_agent", "review"]:
        workflow.add_edge(agent, "orchestrator")
    workflow.add_edge("hotel_retry", "hotel")
    workflow.add_edge("budget_reoptimize", "budget")
    workflow.add_edge("itinerary_retry", "itinerary_agent")
    workflow.add_edge("force_approve", "pdf_generator")
    
    # PDF generator routes to finalize
    workflow.add_edge("pdf_generator", "finalize")
    workflow.add_edge("finalize", END)
    
    return workflow.compile()


# Singleton compiled workflow
_compiled_workflow = None


def get_workflow():
    global _compiled_workflow
    if _compiled_workflow is None:
        _compiled_workflow = build_workflow()
    return _compiled_workflow
