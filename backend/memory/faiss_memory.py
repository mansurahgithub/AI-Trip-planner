import os
import json
import pickle
from typing import Dict, Any, List, Optional
from pathlib import Path

try:
    import faiss
    import numpy as np
    from sentence_transformers import SentenceTransformer
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

MEMORY_DIR = Path("./memory_store")
MEMORY_DIR.mkdir(exist_ok=True)


class TripMemorySystem:
    def __init__(self):
        self.memory_file = MEMORY_DIR / "trip_history.json"
        self.index_file = MEMORY_DIR / "faiss.index"
        self.metadata_file = MEMORY_DIR / "metadata.pkl"
        
        self.memories: List[Dict] = self._load_memories()
        
        if FAISS_AVAILABLE:
            self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
            self.index = self._load_or_create_index()
        else:
            self.encoder = None
            self.index = None
    
    def _load_memories(self) -> List[Dict]:
        if self.memory_file.exists():
            try:
                with open(self.memory_file) as f:
                    return json.load(f)
            except Exception:
                return []
        return []
    
    def _load_or_create_index(self):
        if not FAISS_AVAILABLE:
            return None
        if self.index_file.exists() and len(self.memories) > 0:
            try:
                return faiss.read_index(str(self.index_file))
            except Exception:
                pass
        return faiss.IndexFlatL2(384)  # MiniLM embedding dim
    
    def store_trip(self, session_id: str, trip_data: Dict[str, Any]) -> None:
        """Store a completed trip plan in memory."""
        memory_entry = {
            "session_id": session_id,
            "destination": trip_data.get("trip_preferences", {}).get("destination", ""),
            "source": trip_data.get("trip_preferences", {}).get("source", ""),
            "travel_type": trip_data.get("user_profile", {}).get("travel_type", ""),
            "budget": trip_data.get("trip_preferences", {}).get("budget", 0),
            "preferences": trip_data.get("trip_preferences", {}),
            "summary": trip_data.get("final_plan", {}).get("summary", ""),
        }
        
        self.memories.append(memory_entry)
        
        # Save to disk
        with open(self.memory_file, "w") as f:
            json.dump(self.memories, f, indent=2)
        
        # Update FAISS index
        if FAISS_AVAILABLE and self.encoder and self.index is not None:
            text = f"{memory_entry['destination']} {memory_entry['travel_type']} {memory_entry['summary']}"
            embedding = self.encoder.encode([text])
            self.index.add(np.array(embedding).astype("float32"))
            faiss.write_index(self.index, str(self.index_file))
    
    def retrieve_similar_trips(self, destination: str, travel_type: str, k: int = 3) -> List[Dict]:
        """Retrieve similar past trips from memory."""
        if not self.memories:
            return []
        
        if FAISS_AVAILABLE and self.encoder and self.index is not None and self.index.ntotal > 0:
            query = f"{destination} {travel_type}"
            embedding = self.encoder.encode([query])
            distances, indices = self.index.search(np.array(embedding).astype("float32"), min(k, len(self.memories)))
            return [self.memories[i] for i in indices[0] if i < len(self.memories)]
        
        # Fallback: keyword search
        results = [m for m in self.memories 
                   if destination.lower() in m.get("destination", "").lower()
                   or travel_type.lower() in m.get("travel_type", "").lower()]
        return results[:k]
    
    def get_user_preferences(self, travel_type: str) -> Optional[Dict]:
        """Get aggregated preferences for a travel type."""
        matching = [m for m in self.memories if m.get("travel_type") == travel_type]
        if not matching:
            return None
        return matching[-1].get("preferences")


# Singleton
_memory_system: Optional[TripMemorySystem] = None


def get_memory_system() -> TripMemorySystem:
    global _memory_system
    if _memory_system is None:
        _memory_system = TripMemorySystem()
    return _memory_system
