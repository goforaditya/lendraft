import json
import os
from typing import Dict, Any, List
# from langchain.storage import LocalFileStore # Optional
# from langgraph.checkpoint.redis import RedisSaver # If redis is available

class MemoryManager:
    """
    Manages 3 types of memory:
    1. Session (Short-term): Handled by LangGraph Checkpointer (Redis/Memory).
    2. Long-term (Store): User profile and preferences.
    3. Knowledge (Graph): The domain data.
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        # Simple file-based store for MVP "Long term" memory
        self.store_path = f"memory_{user_id}.json"
        
    def load_long_term_memory(self) -> Dict[str, Any]:
        if os.path.exists(self.store_path):
            with open(self.store_path, "r") as f:
                return json.load(f)
        return {"preferences": {}, "known_concepts": []}

    def save_long_term_memory(self, memory: Dict[str, Any]):
        with open(self.store_path, "w") as f:
            json.dump(memory, f, indent=2)

    def trim_history(self, messages: List[Any], max_tokens=2000):
        """
        Implements TTL / Token-based windowing.
        In a real app, this would use tiktoken.
        """
        # Simple heuristic: last 10 messages
        if len(messages) > 10:
            return messages[-10:]
        return messages

# Helper to get checkpointer
def get_checkpointer():
    """
    Returns a RedisSaver if available, else MemorySaver.
    """
    try:
        from langgraph.checkpoint.redis import RedisSaver
        from redis import Redis
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_client = Redis(host=redis_host, port=6379, db=0)
        return RedisSaver(sync_connection=redis_client)
    except ImportError:
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()
    except Exception:
        # Fallback if Redis logic fails
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()
