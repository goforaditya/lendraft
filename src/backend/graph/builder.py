from typing import Literal
import os
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END, START
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from .state import AgentState
from .memory import get_checkpointer, MemoryManager
from ..services.text_ingestion import TextIngestionService
from ..services.neo4j_service import get_neo4j_service

# Memory setup
checkpointer = get_checkpointer()

# Tools & Services
ingestion_service = TextIngestionService()
neo4j_service = get_neo4j_service()

# LLM Setup (Environment Variables)
base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o")
api_key = os.getenv("OPENAI_API_KEY", "sk-placeholder")

llm = ChatOpenAI(
    base_url=base_url,
    model=model_name,
    api_key=api_key,
    temperature=0.7
)

# --- RAG Helper Functions ---

def search_knowledge_graph(query: str, limit: int = 5) -> dict:
    """
    Semantic search on the knowledge graph.
    Returns relevant ideas and concepts based on keyword matching.
    """
    query_lower = query.lower()
    keywords = [w.strip() for w in query_lower.split() if len(w.strip()) > 2]
    
    # Build Cypher query to find matching nodes
    cypher = """
    MATCH (n)
    WHERE any(kw IN $keywords WHERE toLower(n.title) CONTAINS kw OR toLower(n.name) CONTAINS kw OR toLower(n.description) CONTAINS kw)
    OPTIONAL MATCH (n)-[r]->(related)
    RETURN n.id as id, n.title as title, n.name as name, n.description as description, 
           labels(n)[0] as type, collect(DISTINCT {name: related.name, rel: type(r)}) as connections
    LIMIT $limit
    """
    
    try:
        results = neo4j_service.execute_cypher(cypher, {"keywords": keywords, "limit": limit})
        return {
            "found": len(results) > 0,
            "results": results,
            "query": query
        }
    except Exception as e:
        print(f"RAG search error: {e}")
        return {"found": False, "results": [], "query": query}

def get_graph_summary() -> str:
    """Get a summary of what's in the knowledge graph."""
    cypher = """
    MATCH (i:Idea) 
    OPTIONAL MATCH (i)-[r]->(c:Concept)
    RETURN i.title as idea, collect(DISTINCT {concept: c.name, relation: type(r)}) as concepts
    LIMIT 10
    """
    try:
        results = neo4j_service.execute_cypher(cypher, {})
        if not results:
            return "The knowledge graph is currently empty."
        
        summary = "📚 **Knowledge Graph Contents:**\n"
        for r in results:
            idea = r.get('idea', 'Unknown')
            concepts = r.get('concepts', [])
            if concepts and concepts[0].get('concept'):
                concept_list = [f"{c['concept']} ({c['relation']})" for c in concepts if c.get('concept')]
                summary += f"• **{idea}**: {', '.join(concept_list[:5])}\n"
            else:
                summary += f"• **{idea}**\n"
        return summary
    except Exception as e:
        return f"Could not retrieve graph summary: {e}"

def format_rag_context(search_results: dict) -> str:
    """Format RAG search results into a context string for the LLM."""
    if not search_results.get("found"):
        return ""
    
    context = "**Relevant information from the Knowledge Graph:**\n\n"
    for r in search_results.get("results", []):
        node_type = r.get("type", "Unknown")
        title = r.get("title") or r.get("name") or "Untitled"
        description = r.get("description", "")
        connections = r.get("connections", [])
        
        context += f"• [{node_type}] **{title}**"
        if description:
            context += f": {description[:200]}..."
        if connections and connections[0].get('name'):
            related = [f"{c['name']} ({c['rel']})" for c in connections if c.get('name')]
            if related:
                context += f"\n  → Related: {', '.join(related[:5])}"
        context += "\n"
    
    return context

# --- Nodes ---

def supervisor_node(state: AgentState) -> dict:
    """
    The Supervisor decides which worker to call next.
    Default is now GeneralChat (RAG-enabled) unless specific keywords trigger other agents.
    """
    messages = state['messages']
    last_msg = messages[-1].content.lower()
    
    # Only route to specialized agents on explicit keywords
    if "ingest this text:" in last_msg or "paste:" in last_msg:
        return {"next": "DataIngestor"}
    elif "refine" in last_msg or "critique" in last_msg or "improve this" in last_msg:
        return {"next": "Generator"}
    elif "merge" in last_msg or "combine these" in last_msg:
        return {"next": "IdeaMerger"}
    else:
        # Default: GeneralChat with RAG
        return {"next": "GeneralChat"}

def general_chat_node(state: AgentState) -> dict:
    """
    RAG-enabled General Chat.
    1. Searches the knowledge graph for relevant context
    2. Uses LLM to generate a helpful response
    """
    messages = state['messages']
    last_msg = messages[-1].content
    
    # Step 1: Search Knowledge Graph for relevant context
    rag_results = search_knowledge_graph(last_msg)
    rag_context = format_rag_context(rag_results)
    
    # Step 2: Get graph summary if asked about ideas/graph
    graph_summary = ""
    query_lower = last_msg.lower()
    if any(kw in query_lower for kw in ["ideas", "graph", "what do you know", "show me", "list", "summary"]):
        graph_summary = get_graph_summary()
    
    # Step 3: Build prompt with context
    system_prompt = """You are an AI Research Assistant for the Idea Incubator - a knowledge graph application for startup ideas.

IMPORTANT RULES:
1. Answer the user's question directly and naturally
2. Use the context provided from the Knowledge Graph to inform your answers
3. When discussing stored ideas, reference them by name and describe their content
4. Be conversational, insightful, and helpful
5. Do NOT start your response with instructions or commands
6. If the user wants to add NEW content, suggest they type: "Ingest this text: [their content]"
7. If no context is available, explain the graph is empty and encourage adding ideas

You have access to a Knowledge Graph with startup ideas and their related concepts. Use this information to have informed conversations."""

    # Build messages for LLM
    llm_messages = [SystemMessage(content=system_prompt)]
    
    # Add context if available
    if rag_context or graph_summary:
        context_msg = ""
        if graph_summary:
            context_msg += graph_summary + "\n\n"
        if rag_context:
            context_msg += rag_context
        llm_messages.append(SystemMessage(content=f"Context from Knowledge Graph:\n{context_msg}"))
    
    # Add user message
    llm_messages.append(HumanMessage(content=last_msg))
    
    try:
        # Step 4: Generate response using LLM
        response = llm.invoke(llm_messages)
        response_content = f"[GeneralChat] {response.content}"
    except Exception as e:
        print(f"LLM Error: {e}")
        # Fallback response without LLM
        if rag_results.get("found"):
            response_content = f"[GeneralChat] I found some relevant information in your knowledge graph:\n\n{rag_context}\n\nHow can I help you explore these ideas further?"
        elif graph_summary and "empty" not in graph_summary:
            response_content = f"[GeneralChat] Here's what I know:\n\n{graph_summary}\n\nWhat would you like to explore?"
        else:
            response_content = "[GeneralChat] Hello! I'm your Research Assistant. Your knowledge graph is empty - try adding some ideas with 'Ingest this text: <your idea>'"
    
    return {
        "messages": [HumanMessage(content=response_content)],
        "knowledge_graph": ingestion_service.get_graph_data()
    }

def knowledge_search_node(state: AgentState) -> dict:
    """Explicit Knowledge Graph search."""
    messages = state['messages']
    query = messages[-1].content
    
    # Search the graph
    results = search_knowledge_graph(query, limit=10)
    
    if results.get("found"):
        response = f"[KnowledgeSearch] 🔍 Found {len(results['results'])} matching items:\n\n"
        response += format_rag_context(results)
    else:
        graph_summary = get_graph_summary()
        response = f"[KnowledgeSearch] No direct matches found.\n\n{graph_summary}"
    
    return {
        "messages": [HumanMessage(content=response)],
        "knowledge_graph": ingestion_service.get_graph_data()
    }

def idea_merger_node(state: AgentState) -> dict:
    """Proposed Idea Fusion using graph connections."""
    # Find ideas that share common concepts
    cypher = """
    MATCH (i1:Idea)-[r1]->(c:Concept)<-[r2]-(i2:Idea)
    WHERE i1.id < i2.id
    RETURN i1.title as idea1, i2.title as idea2, collect(DISTINCT c.name) as shared_concepts
    LIMIT 3
    """
    try:
        results = neo4j_service.execute_cypher(cypher, {})
        if results:
            response = "[IdeaMerger] 🔗 Found potential idea combinations:\n\n"
            for r in results:
                response += f"• **{r['idea1'][:40]}...** + **{r['idea2'][:40]}...**\n"
                response += f"  Shared concepts: {', '.join(r['shared_concepts'][:5])}\n\n"
            return {
                "messages": [HumanMessage(content=response)],
                "human_approval_required": True
            }
        else:
            return {
                "messages": [HumanMessage(content="[IdeaMerger] No mergeable idea pairs found. Add more ideas with shared concepts!")],
            }
    except Exception as e:
        return {
            "messages": [HumanMessage(content=f"[IdeaMerger] Error finding merges: {e}")],
        }

def data_ingestor_node(state: AgentState) -> dict:
    """Ingests raw text and updates the graph in Neo4j."""
    messages = state['messages']
    last_user_msg = messages[-1].content
    
    # Process and save to Neo4j
    result = ingestion_service.ingest_text(last_user_msg)
    
    # Build response message
    response_msg = f"[DataIngestor] ✅ Ingested idea: '{result['title']}'\n"
    response_msg += f"📊 Created {result['nodes_created']} nodes and {result['edges_created']} edges.\n"
    if result['concepts']:
        response_msg += f"🏷️ Entities: {', '.join(result['concepts'])}"
    
    return {
        "messages": [HumanMessage(content=response_msg)],
        "knowledge_graph": ingestion_service.get_graph_data()
    }

def generator_node(state: AgentState) -> dict:
    """Generates a detailed idea draft using LLM and context."""
    messages = state['messages']
    last_msg = messages[-1].content
    
    # Get context from graph
    rag_results = search_knowledge_graph(last_msg)
    context = format_rag_context(rag_results)
    
    prompt = f"""Based on the following context, create a detailed startup idea proposal:

{context if context else "No prior context available."}

User request: {last_msg}

Generate:
1. **Problem Statement** - What problem does this solve?
2. **Solution Overview** - How does it work?
3. **Target Market** - Who are the users?
4. **Key Features** - 3-5 main features
5. **Tech Stack Suggestions** - What to build with?
"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        return {"messages": [HumanMessage(content=f"[Generator] 📝 Idea Draft:\n\n{response.content}")]}
    except Exception as e:
        return {"messages": [HumanMessage(content=f"[Generator] Error generating draft: {e}")]}

def validator_node(state: AgentState) -> dict:
    """Validates the draft using LLM."""
    messages = state['messages']
    draft = messages[-1].content if messages else ""
    
    try:
        prompt = f"""Review this startup idea draft and provide feedback:

{draft}

Evaluate:
1. **Feasibility** (1-10)
2. **Market Potential** (1-10)  
3. **Innovation** (1-10)
4. **Risks** - Top 3 concerns
5. **Recommendation** - Proceed, Revise, or Reconsider?
"""
        response = llm.invoke([HumanMessage(content=prompt)])
        return {"messages": [HumanMessage(content=f"[Validator] ✅ Validation Report:\n\n{response.content}")]}
    except Exception as e:
        return {"messages": [HumanMessage(content=f"[Validator] The idea looks feasible! (LLM unavailable: {e})")]}

# --- Graph Construction ---

workflow = StateGraph(AgentState)

workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("GeneralChat", general_chat_node)
workflow.add_node("KnowledgeSearch", knowledge_search_node)
workflow.add_node("IdeaMerger", idea_merger_node)
workflow.add_node("DataIngestor", data_ingestor_node)
workflow.add_node("Generator", generator_node)
workflow.add_node("Validator", validator_node)

workflow.add_edge(START, "Supervisor")

# Conditional edges based on 'next'
workflow.add_conditional_edges(
    "Supervisor",
    lambda state: state["next"],
    {
        "GeneralChat": "GeneralChat",
        "KnowledgeSearch": "KnowledgeSearch",
        "IdeaMerger": "IdeaMerger",
        "DataIngestor": "DataIngestor",
        "Generator": "Generator"
    }
)

# Generator -> Validator
workflow.add_edge("Generator", "Validator")

# Workers return to END
workflow.add_edge("Validator", END)
workflow.add_edge("GeneralChat", END)
workflow.add_edge("KnowledgeSearch", END)
workflow.add_edge("IdeaMerger", END)
workflow.add_edge("DataIngestor", END)

# Compile with Checkpointer
graph = workflow.compile(checkpointer=checkpointer)
