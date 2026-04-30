#  Multi-Agent AI Trip Planner

A production-grade AI trip planning system that takes a destination and budget and generates a complete, personalised travel plan — including flights, hotels, day-by-day itinerary, weather forecast, budget breakdown, and a downloadable PDF report.

Built with **LangGraph** for multi-agent orchestration, **Groq (Llama 3.3 70B)** for reasoning, and **React + FastAPI** for the full-stack interface.

---

## How It Works

1. User fills in trip details on the **Home Page** (destination, dates, budget, interests)
2. The **Planning Page** shows real-time agent progress as each specialist runs
3. The **Results Page** displays the full plan and offers a PDF download

---

## Architecture

### Multi-Agent Workflow (LangGraph)

The system uses a supervisor-agent pattern. A central **Orchestrator** routes between 9 specialised agents based on completion status and review results.

```
FastAPI POST /plan-trip
        │
        ▼
  initial_state()          ← builds shared TripState dict
        │
        ▼
  ┌─ Orchestrator ──────────────────────────────────────────┐
  │   _make_routing_decision()  →  should_continue()        │
  └──────────────────────────────────────────────────────────┘
        │
        ├──▶ user_input_agent     validates & enriches trip preferences (Groq)
        ├──▶ weather_agent        fetches forecast (OpenWeatherMap)
        ├──▶ transport_agent      searches flights (Tavily)
        ├──▶ hotel_agent          searches hotels (Tavily) + budget check
        ├──▶ places_agent         fetches attractions (Tavily + Groq parse)
        ├──▶ budget_agent         computes cost breakdown (pure Python)
        ├──▶ itinerary_agent      builds day-by-day plan (Groq)
        │
        ▼
  final_review_agent        scores quality (0–100), flags issues
        │
        ├── approved ──▶ generate_pdf()  →  finalize_state()  →  END
        │
        └── not approved
              ├── budget issue   →  hotel_retry  →  hotel_agent (downgrade pref)
              │                  →  budget_reoptimize  →  budget_agent
              ├── itinerary gap  →  itinerary_retry  →  itinerary_agent
              └── max retries    →  force_approve  →  generate_pdf()
```

### Quality Score
The review agent scores each plan out of 100, deducting 15 points per issue found (floor: 60):
- Budget overage vs total trip budget
- Hotel cost exceeding 40% of budget
- Itinerary day count less than requested duration

---

##  Project Structure

```
backend/
├── main.py                  # FastAPI app — endpoints, session management
├── state.py                 # TripState TypedDict + initial_state()
├── workflow.py              # LangGraph graph — nodes, edges, compilation
├── llm_config.py            # Groq LLM config (llama-3.3-70b-versatile)
│
├── agents/
│   ├── orchestrator.py      # Routing logic, retry handlers, finalize_state
│   ├── specialized_agents.py# All 7 specialist agents + review agent
│   └── pdf_agent.py         # ReportLab PDF generation
│
├── tools/
│   ├── weather_tool.py      # OpenWeatherMap API wrapper
│   ├── search_tool.py       # Tavily search — flights & hotels
│   └── places_tool.py       # Tavily + Groq — tourist attractions
│
├── memory/
│   └── faiss_memory.py      # FAISS vector store + JSON trip history
│
└── generated_pdfs/          # Output directory for PDF reports

frontend/
├── src/
│   ├── pages/
│   │   ├── HomePage.jsx     # Trip input form
│   │   ├── PlanningPage.jsx # Real-time agent progress tracking
│   │   └── ResultsPage.jsx  # Full plan display + PDF download
│   ├── utils/
│   │   └── api.js           # Axios API calls to FastAPI backend
│   ├── App.jsx              # Route definitions
│   ├── main.jsx             # React entry point
│   └── index.css            # Global styles
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/plan-trip` | Start trip planning — returns `session_id` |
| `GET` | `/status/{session_id}` | Poll agent progress, statuses, messages |
| `GET` | `/download-pdf/{session_id}` | Download the generated PDF report |
| `GET` | `/full-plan/{session_id}` | Get complete plan data as JSON |
| `GET` | `/health` | Check API key configuration status |
| `GET` | `/docs` | Auto-generated Swagger UI |

### POST `/plan-trip` — Request Body

```json
{
  "source": "Bangalore",
  "destination": "Kerala",
  "start_date": "2025-02-10",
  "end_date": "2025-02-15",
  "budget": 50000,
  "currency": "INR",
  "num_travelers": 2,
  "travel_type": "couple",
  "hotel_preference": "mid-range",
  "food_preference": "local cuisine",
  "transport_preference": "flight",
  "places_of_interest": ["nature", "backwaters", "culture"],
  "special_requests": "vegetarian food preferred",
  "traveler_name": "Mansurah",
  "email": "mansurah@example.com"
}
```

### GET `/status/{session_id}` — Response

```json
{
  "session_id": "uuid",
  "status": "running",
  "agent_statuses": {
    "user_input": "completed",
    "weather": "completed",
    "hotel": "running",
    "itinerary": "pending"
  },
  "messages": ["Weather agent: forecast fetched for Kerala", "..."],
  "progress_percent": 45,
  "pdf_ready": false,
  "pdf_download_url": null
}
```

---

## Agent Reference

| Agent | Source of data | Output key in state |
|-------|---------------|-------------------|
| `user_input_agent` | Groq LLM | `trip_preferences` (enriched) |
| `weather_agent` | OpenWeatherMap API | `weather_data` |
| `transport_agent` | Tavily Search (×2) | `transport_data` |
| `hotel_agent` | Tavily Search | `hotel_data` |
| `places_agent` | Tavily Search + Groq parse | `places_data` |
| `budget_agent` | Pure Python computation | `budget_summary` |
| `itinerary_agent` | Groq LLM | `itinerary` |
| `final_review_agent` | Deterministic checks | `review_status` |
| `generate_pdf` | ReportLab | `pdf_status`, `pdf_path` |

---

##  Memory System

Completed trips are stored for future similarity retrieval using FAISS vector search.

```
memory_store/
├── trip_history.json    # Human-readable — destination, budget, preferences, summary
└── faiss.index          # Binary — 384-dim sentence embeddings for similarity search
```

Each trip summary (e.g. `"5-day couple trip to Kerala"`) is encoded using `sentence-transformers/all-MiniLM-L6-v2` and stored as a vector. Future calls to `retrieve_similar_trips()` will return the top-k most similar past trips.

> **Note:** Storage is active. Retrieval (`retrieve_similar_trips`) is implemented but not yet wired into the planning agents — a planned enhancement.

---

##  Setup & Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- API keys (see below)

### Backend

```bash
# Clone the repo
git clone https://github.com/your-username/ai-trip-planner.git
cd ai-trip-planner/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys (see Environment Variables section)

# Start the server
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend

```bash
cd ../frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend runs on `http://localhost:5173` and the backend on `http://localhost:8001`.

---

##  Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Required — core LLM
GROQ_API_KEY=your_groq_api_key

# Required — weather forecast
OPENWEATHERMAP_API_KEY=your_openweathermap_key

# Required — flights, hotels, and places search
TAVILY_API_KEY=your_tavily_api_key

# Optional — observability/tracing dashboard
LANGSMITH_API_KEY=your_langsmith_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=trip-planner
```

### Getting API Keys

| Service | Free tier | Link |
|---------|-----------|------|
| Groq | 14,400 req/day | [console.groq.com](https://console.groq.com) |
| OpenWeatherMap | 1,000 req/day | [openweathermap.org/api](https://openweathermap.org/api) |
| Tavily | 1,000 req/month | [tavily.com](https://tavily.com) |
| LangSmith | Free | [smith.langchain.com](https://smith.langchain.com) |

> **LangSmith is optional.** The system works fully without it — it only adds a tracing dashboard for debugging agent runs.

---

##  Key Dependencies

### Backend
```
fastapi
uvicorn
langgraph
langchain-groq
langchain-core
tavily-python
requests
reportlab
faiss-cpu
sentence-transformers
python-dotenv
```

### Frontend
```
react
react-router-dom
axios
```

---

##  Retry & Fault Tolerance

The orchestrator handles failures automatically before the plan is ever shown to the user:

| Issue detected | Action | Max retries |
|---------------|--------|-------------|
| Hotel over budget | Downgrade preference (luxury→mid-range→budget), re-run hotel agent | 2 |
| Total budget exceeded | Re-run budget agent with reoptimisation | 2 |
| Itinerary incomplete | Rebuild itinerary from scratch | 2 |
| All retries exhausted | Force-approve with a note, generate PDF anyway | — |

---

##  Generated PDF Sections

The PDF report generated by ReportLab includes:

1. **Cover Page** — destination, route, dates, travelers, quality score
2. **Trip Summary** — enriched preferences at a glance
3. **Flights & Transport** — outbound/return options, local transport
4. **Hotel Recommendations** — top options with ratings and amenities
5. **Weather Forecast** — per-day forecast with packing suggestions
6. **Day-by-Day Itinerary** — morning/afternoon/evening slots with costs and tips
7. **Budget Breakdown** — category-wise spend vs allocation
8. **Top Attractions** — sorted by rating
9. **Packing Checklist** — weather and activity appropriate
10. **Emergency Contacts** — police, ambulance, tourist helpline

---

## Known Limitations

- **Session storage is in-memory** — restarting the backend clears all active sessions. Use Redis in production.
- **FAISS retrieval not yet wired** — past trips are stored but not used to influence new plans yet.
- **Tavily free tier** — 1,000 searches/month; each trip uses up to 10 searches (2 flights + 1 hotel + up to 8 places).
- **No authentication** — the API is open. Add API key auth or OAuth before deploying publicly.

