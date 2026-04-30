"""
FastAPI Backend for Multi-Agent Trip Planner
Endpoints: POST /plan-trip, GET /download-pdf/{session_id}, GET /status/{session_id}
"""
import asyncio
import json
import uuid
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

from state import initial_state, TripState
from workflow import get_workflow
from memory.faiss_memory import get_memory_system

# Auto-enable LangSmith tracing when API key is present in environment.
if os.getenv("LANGSMITH_API_KEY"):
    os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
    os.environ.setdefault("LANGCHAIN_PROJECT", "trip-planner")

app = FastAPI(
    title="Multi-Agent Trip Planner API",
    description="Production-grade AI Trip Planning System powered by LangGraph + Groq",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store (use Redis in production)
sessions: Dict[str, Dict[str, Any]] = {}


#  Request/Response Models 

class TripRequest(BaseModel):
    source: str = Field(..., example="Bangalore")
    destination: str = Field(..., example="Goa")
    start_date: str = Field(..., example="2024-12-20")
    end_date: str = Field(..., example="2024-12-25")
    budget: int = Field(..., example=30000, description="Total budget in INR")
    currency: str = Field(default="INR")
    num_travelers: int = Field(default=2, ge=1, le=20)
    travel_type: str = Field(default="couple", description="solo/couple/family/business")
    hotel_preference: str = Field(default="mid-range", description="budget/mid-range/luxury")
    food_preference: str = Field(default="local cuisine")
    transport_preference: str = Field(default="flight", description="flight/train/car")
    places_of_interest: list = Field(default=["sightseeing", "food", "beach"])
    special_requests: str = Field(default="")
    traveler_name: str = Field(default="Traveler")
    email: str = Field(default="")


class TripResponse(BaseModel):
    session_id: str
    status: str
    message: str


class PlanStatus(BaseModel):
    session_id: str
    status: str
    agent_statuses: Dict[str, str]
    messages: list
    progress_percent: int
    final_plan: Optional[Dict] = None
    pdf_ready: bool = False
    pdf_download_url: Optional[str] = None


#  Background Task 

def run_trip_planner(session_id: str, trip_data: Dict[str, Any]):
    """Run the LangGraph workflow in background."""
    try:
        sessions[session_id]["status"] = "running"
        
        state = initial_state(session_id, trip_data)
        sessions[session_id]["state"] = state
        
        workflow = get_workflow()
        
        # Stream updates through the workflow
        for chunk in workflow.stream(state, {"recursion_limit": 50}):
            for node_name, node_state in chunk.items():
                if isinstance(node_state, dict):
                    # Merge updates into session state
                    current = sessions[session_id].get("state", {})
                    merged = {**current, **node_state}
                    sessions[session_id]["state"] = merged
                    sessions[session_id]["last_node"] = node_name
        
        # Final state
        final_state = sessions[session_id].get("state", {})
        pdf_path = final_state.get("pdf_path")
        
        sessions[session_id]["status"] = "completed"
        sessions[session_id]["pdf_path"] = pdf_path
        
        # Store in memory
        memory = get_memory_system()
        memory.store_trip(session_id, final_state)
        
    except Exception as e:
        sessions[session_id]["status"] = "failed"
        sessions[session_id]["error"] = str(e)
        print(f"[ERROR] Session {session_id}: {e}")
        import traceback; traceback.print_exc()


#  Endpoints 

@app.post("/plan-trip", response_model=TripResponse)
async def plan_trip(request: TripRequest, background_tasks: BackgroundTasks):
    """Start the multi-agent trip planning workflow."""
    session_id = str(uuid.uuid4())
    
    sessions[session_id] = {
        "status": "initializing",
        "trip_data": request.dict(),
        "state": {},
        "pdf_path": None,
        "error": None,
    }
    
    background_tasks.add_task(run_trip_planner, session_id, request.dict())
    
    return TripResponse(
        session_id=session_id,
        status="started",
        message=f"Trip planning started! Track progress with session ID: {session_id}",
    )


@app.get("/status/{session_id}", response_model=PlanStatus)
async def get_status(session_id: str):
    """Get real-time status of trip planning workflow."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    state = session.get("state", {})
    agent_statuses = state.get("agent_statuses", {})
    messages = state.get("messages", [])
    pdf_status = state.get("pdf_status", {})
    status = session.get("status", "unknown")
    
    # Calculate progress
    completed = sum(1 for s in agent_statuses.values() if s == "completed")
    total = max(len(agent_statuses), 1)
    progress = min(int((completed / total) * 100), 99)
    if status == "completed":
        progress = 100
    
    pdf_path = session.get("pdf_path")
    pdf_ready = pdf_status.get("generated", False) or (pdf_path is not None)
    
    return PlanStatus(
        session_id=session_id,
        status=status,
        agent_statuses=agent_statuses,
        messages=messages,
        progress_percent=progress,
        final_plan=state.get("final_plan") if status == "completed" else None,
        pdf_ready=pdf_ready,
        pdf_download_url=f"/download-pdf/{session_id}" if pdf_ready else None,
    )


@app.get("/download-pdf/{session_id}")
async def download_pdf(session_id: str):
    """Download the generated PDF travel report."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    pdf_path = session.get("pdf_path")
    
    if not pdf_path or not Path(pdf_path).exists():
        # Check in generated_pdfs folder
        fallback = Path(f"./generated_pdfs/trip_plan_{session_id}.pdf")
        if fallback.exists():
            pdf_path = str(fallback)
        else:
            raise HTTPException(status_code=404, detail="PDF not yet generated")
    
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"trip_plan_{session_id[:8]}.pdf",
    )


@app.get("/full-plan/{session_id}")
async def get_full_plan(session_id: str):
    """Get the complete trip plan data as JSON."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    if session.get("status") != "completed":
        raise HTTPException(status_code=202, detail="Trip planning still in progress")
    
    state = session.get("state", {})
    return {
        "session_id": session_id,
        "trip_preferences": state.get("trip_preferences", {}),
        "user_profile": state.get("user_profile", {}),
        "weather_data": state.get("weather_data", {}),
        "hotel_data": state.get("hotel_data", {}),
        "transport_data": state.get("transport_data", {}),
        "places_data": state.get("places_data", {}),
        "budget_summary": state.get("budget_summary", {}),
        "itinerary": state.get("itinerary", {}),
        "final_plan": state.get("final_plan", {}),
        "review_status": state.get("review_status", {}),
        "pdf_status": state.get("pdf_status", {}),
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "groq_configured": bool(os.getenv("GROQ_API_KEY")),
        "weather_configured": bool(os.getenv("OPENWEATHERMAP_API_KEY")),
        "places_configured": bool(os.getenv("GOOGLE_PLACES_API_KEY")),
        "tavily_configured": bool(os.getenv("TAVILY_API_KEY")),
        "active_sessions": len(sessions),
    }


@app.get("/")
async def root():
    return {
        "name": "Multi-Agent Trip Planner API",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)

