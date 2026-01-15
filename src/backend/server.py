import os
import uvicorn
import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import asyncio
import sys

# Add parent path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.graph.builder import graph
from backend.services.text_ingestion import TextIngestionService
from backend.services.neo4j_service import get_neo4j_service
from langchain_core.messages import HumanMessage

app = FastAPI(title="LangGraph Idea Incubator")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services
ingestion_service = TextIngestionService()
neo4j_service = get_neo4j_service()

class ChatRequest(BaseModel):
    message: str
    thread_id: str
    user_id: str

class IngestRequest(BaseModel):
    text: str
    user_id: Optional[str] = "default_user"

@app.get("/")
async def root():
    return {"message": "LangGraph Idea Incubator API is running", "status": "healthy"}

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """
    Main chat endpoint that runs the LangGraph.
    Returns response with processing steps for timeline display.
    """
    processing_steps = []
    start_time = time.time()
    
    try:
        # Step 1: Initialize
        processing_steps.append({
            "step": 1,
            "icon": "🎯",
            "action": "Supervisor received input",
            "detail": f"Message: {request.message[:50]}...",
            "timestamp": time.time() - start_time
        })
        
        initial_state = {
            "messages": [HumanMessage(content=request.message)],
            "user_id": request.user_id
        }
        
        config = {"configurable": {"thread_id": request.thread_id}}
        
        response_content = ""
        current_node = "Supervisor"
        step_count = 2
        
        # Run the graph and track each step
        for event in graph.stream(initial_state, config=config):
            for node_name in event:
                current_node = node_name
                elapsed = time.time() - start_time
                
                # Track routing decision
                if node_name == "Supervisor":
                    next_node = event[node_name].get("next", "Unknown")
                    processing_steps.append({
                        "step": step_count,
                        "icon": "🔀",
                        "action": f"Routing to: {next_node}",
                        "detail": "Supervisor analyzed input and selected worker",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                # Track DataIngestor
                elif node_name == "DataIngestor":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "📝",
                        "action": "Extracting concepts",
                        "detail": "Parsing text and identifying entities",
                        "timestamp": elapsed
                    })
                    step_count += 1
                    
                    kg = event[node_name].get("knowledge_graph", {})
                    nodes = kg.get("nodes", [])
                    links = kg.get("links", [])
                    
                    processing_steps.append({
                        "step": step_count,
                        "icon": "💾",
                        "action": "Saving to Neo4j",
                        "detail": f"Creating {len(nodes)} nodes, {len(links)} edges",
                        "timestamp": elapsed + 0.1
                    })
                    step_count += 1
                
                # Track other nodes
                elif node_name == "GeneralChat":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "💬",
                        "action": "General Chat responding",
                        "detail": "Generating conversational response",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                elif node_name == "KnowledgeSearch":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "🔍",
                        "action": "Searching Knowledge Graph",
                        "detail": "Querying Neo4j for matching ideas",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                elif node_name == "IdeaMerger":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "🔗",
                        "action": "Analyzing ideas for merge",
                        "detail": "Finding compatible ideas to combine",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                elif node_name == "Generator":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "✨",
                        "action": "Generating idea draft",
                        "detail": "Creating detailed proposal",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                elif node_name == "Validator":
                    processing_steps.append({
                        "step": step_count,
                        "icon": "✅",
                        "action": "Validating draft",
                        "detail": "Checking feasibility and quality",
                        "timestamp": elapsed
                    })
                    step_count += 1
                
                # Capture response
                if "messages" in event[node_name]:
                    last_msg = event[node_name]["messages"][-1]
                    response_content = last_msg.content
        
        # Final step
        total_time = time.time() - start_time
        processing_steps.append({
            "step": step_count,
            "icon": "🏁",
            "action": "Processing complete",
            "detail": f"Total time: {total_time:.2f}s",
            "timestamp": total_time
        })
        
        # Get updated graph
        graph_data = ingestion_service.get_graph_data()
        
        return {
            "response": response_content,
            "node": current_node,
            "graph": graph_data,
            "processing_steps": processing_steps,
            "total_time": total_time
        }
        
    except Exception as e:
        print(f"Chat error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "response": f"Error: {str(e)}",
            "node": "Error",
            "graph": {"nodes": [], "links": []},
            "processing_steps": [{
                "step": 1,
                "icon": "❌",
                "action": "Error occurred",
                "detail": str(e),
                "timestamp": 0
            }],
            "total_time": 0
        }

@app.post("/ingest")
async def ingest_text(request: IngestRequest):
    """
    Direct ingestion endpoint - bypasses chat for direct text processing.
    """
    try:
        result = ingestion_service.ingest_text(request.text)
        graph_data = ingestion_service.get_graph_data()
        
        return {
            "success": True,
            "message": f"Ingested idea: {result['title']}",
            "details": result,
            "graph": graph_data
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Ingestion failed: {str(e)}",
            "graph": {"nodes": [], "links": []}
        }

@app.get("/graph")
async def get_graph():
    """
    Returns the current knowledge graph for visualization.
    """
    try:
        graph_data = ingestion_service.get_graph_data()
        return {
            "success": True,
            "graph": graph_data,
            "node_count": len(graph_data.get("nodes", [])),
            "edge_count": len(graph_data.get("links", []))
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "graph": {"nodes": [], "links": []}
        }

@app.get("/graph/state/{thread_id}")
async def get_state(thread_id: str):
    """
    Returns the current state of the graph for visualization.
    """
    graph_data = ingestion_service.get_graph_data()
    return {
        "thread_id": thread_id,
        "current_node": "idle",
        "graph": graph_data
    }

@app.get("/memory/view/{user_id}")
async def get_memory_view(user_id: str):
    """
    Returns the Long-term (Knowledge Graph) and Short-term memory.
    """
    graph_data = ingestion_service.get_graph_data()
    return {
        "user_id": user_id,
        "knowledge_graph": graph_data
    }

@app.delete("/graph/clear")
async def clear_graph():
    """Clear the knowledge graph (for testing)."""
    try:
        neo4j_service.clear_graph()
        return {"success": True, "message": "Graph cleared"}
    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
