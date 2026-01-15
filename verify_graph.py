import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from langchain_core.messages import HumanMessage
from backend.graph.builder import graph

def verify_flow():
    print("--- 1. Testing Supervisor Routing (Data Ingestion) ---")
    initial_state = {
        "messages": [HumanMessage(content="Please ingest this text: AI Agents are the future.")],
        "user_id": "test_user"
    }
    # stream returns Iterator[dict]
    for event in graph.stream(initial_state):
        if "Supervisor" in event:
            print(f"Supervisor routed to: {event['Supervisor']['next']}")
        if "DataIngestor" in event:
            print(f"DataIngestor Output: {event['DataIngestor']['messages'][0].content}")
            print(f"Knowledge Graph Nodes: {len(event['DataIngestor'].get('knowledge_graph', {}).get('nodes', {}))}")

    print("\n--- 2. Testing Generator/Validator Loop (Refinement) ---")
    refine_state = {
        "messages": [HumanMessage(content="Can you refine this idea?")],
        "user_id": "test_user"
    }
    for event in graph.stream(refine_state):
        if "Supervisor" in event:
            print(f"Supervisor routed to: {event['Supervisor']['next']}")
        if "Generator" in event:
            print("Generator created draft.")
        if "Validator" in event:
            print(f"Validator Output: {event['Validator']['messages'][0].content}")

    print("\n--- Verification Complete ---")

if __name__ == "__main__":
    # Mock OPENAI_API_KEY if not set to prevent crashing on import (though we mock LLM logic in nodes mostly)
    if "OPENAI_API_KEY" not in os.environ:
        os.environ["OPENAI_API_KEY"] = "sk-mock-key"
    
    verify_flow()
