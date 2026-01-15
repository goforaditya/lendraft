import sys
import os
import time

# Add src to path to import backend modules
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from langchain_core.messages import HumanMessage
from backend.graph.builder import graph

def test_ingestion(filepath):
    print(f"--- Reading {filepath} ---")
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    print(f"Content length: {len(content)} chars")
    
    # Simulate the "Ingest this text: <content>" input
    # Truncate content for display if too long
    input_text = f"Ingest this text:\n\n{content}"
    
    initial_state = {
        "messages": [HumanMessage(content=input_text)],
        "user_id": "test_user_docker"
    }

    print("--- Starting Graph Execution ---")
    event_count = 0
    config = {"configurable": {"thread_id": "test_thread_1"}}
    try:
        for event in graph.stream(initial_state, config=config):
            event_count += 1
            if "Supervisor" in event:
                print(f"[Supervisor] Routed to: {event['Supervisor'].get('next')}")
            if "DataIngestor" in event:
                di_out = event['DataIngestor']
                print(f"[DataIngestor] processed message.")
                if 'knowledge_graph' in di_out:
                    kg = di_out['knowledge_graph']
                    nodes = kg.get('nodes', [])
                    edges = kg.get('edges', [])
                    print(f"[DataIngestor] Generated {len(nodes)} Nodes and {len(edges)} Edges.")
                    # Print a few sample nodes
                    for n in nodes[:3]:
                        print(f"  - Node: {n.get('id')} ({n.get('type')})")
    except Exception as e:
        print(f"Graph execution failed: {e}")

    print(f"--- Finished. Total events: {event_count} ---")

if __name__ == "__main__":
    # Mock API Key if missing
    if "OPENAI_API_KEY" not in os.environ:
        os.environ["OPENAI_API_KEY"] = "sk-mock-key"
    
    # Allow passing file via args, default to research/ideas.md
    target_file = "research/ideas.md"
    if len(sys.argv) > 1:
        target_file = sys.argv[1]
        
    abs_path = os.path.join(os.getcwd(), target_file)
    test_ingestion(abs_path)
