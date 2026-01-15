from typing import TypedDict, Annotated, List, Dict, Any, Union, Optional
from langchain_core.messages import BaseMessage
import operator

class Idea(TypedDict):
    id: str
    title: str
    description: str
    tags: List[str]
    derived_from: List[str] # IDs of parent ideas

class KnowledgeGraph(TypedDict):
    nodes: Dict[str, Idea]
    edges: List[Dict[str, Any]] # Source, Target, Relation

class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    user_id: str
    next: str
    # Short-term session context
    session_context: Dict[str, Any]
    # Long-term knowledge graph (in-memory snapshot for the graph logic)
    knowledge_graph: KnowledgeGraph
    # For HITL
    human_approval_required: bool
    proposed_merge: Optional[Dict[str, Any]]
