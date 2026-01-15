# Contributing to LangGraph Idea Incubator

Thank you for your interest in contributing! This document provides comprehensive technical details about the project architecture, development setup, and contribution guidelines.

## Table of Contents

- [Development Environment Setup](#development-environment-setup)
- [Architecture Overview](#architecture-overview)
- [Backend Deep Dive](#backend-deep-dive)
- [Frontend Deep Dive](#frontend-deep-dive)
- [Testing](#testing)
- [Code Style](#code-style)
- [Pull Request Process](#pull-request-process)

---

## Development Environment Setup

### Prerequisites

- **Python 3.10+** (backend development)
- **Node.js 18+** (frontend development)
- **Docker & Docker Compose** (containerized development)
- **Git**

### Option 1: Docker Development (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/lendraft.git
cd lendraft

# Copy environment template
cp .env.example .env
# Edit .env with your API keys

# Start all services
docker compose up --build
```

### Option 2: Local Development

#### Backend Setup

```bash
# Create virtual environment
cd src/backend
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r ../../requirements.txt

# Set environment variables
export GEMINI_API_KEY="your-key"
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="your-password"
export REDIS_HOST="localhost"

# Run the server
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup

```bash
cd src/frontend
npm install
npm run dev
```

#### Infrastructure

```bash
# Start Neo4j and Redis only
docker compose up neo4j redis -d
```

---

## Architecture Overview

### System Components

```
┌──────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                 │
├──────────────────────────────────────────────────────────────────────────┤
│  React Application (Vite + TypeScript)                                   │
│  ├── Chat Interface          - User message input/output                 │
│  ├── Processing Pipeline     - Real-time step visualization             │
│  └── Knowledge Graph         - Interactive force-directed graph         │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ HTTP + Server-Sent Events (SSE)
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                              API LAYER                                    │
├──────────────────────────────────────────────────────────────────────────┤
│  FastAPI Server (server.py)                                               │
│  ├── POST /api/chat          - Process messages, return SSE stream      │
│  ├── GET  /api/graph         - Retrieve full knowledge graph            │
│  └── CORS middleware         - Cross-origin request handling            │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                           AGENT LAYER (LangGraph)                         │
├──────────────────────────────────────────────────────────────────────────┤
│  Multi-Agent State Graph (graph/builder.py)                              │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐  │
│  │                        SUPERVISOR NODE                              │  │
│  │  - Analyzes incoming messages                                       │  │
│  │  - Routes to appropriate specialized agent                          │  │
│  │  - Keywords: "ingest" → DataIngestor, "refine" → Generator         │  │
│  │  - Default: GeneralChat (RAG-enabled)                               │  │
│  └────────────────────────────────────────────────────────────────────┘  │
│           │                    │                    │                     │
│           ▼                    ▼                    ▼                     │
│  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐          │
│  │   DataIngestor   │ │   GeneralChat    │ │    Generator     │          │
│  │                  │ │                  │ │                  │          │
│  │ • Extract        │ │ • RAG search     │ │ • Content        │          │
│  │   entities       │ │ • Context        │ │   refinement     │          │
│  │ • Build          │ │   building       │ │ • Critique       │          │
│  │   relationships  │ │ • LLM response   │ │   generation     │          │
│  │ • Save to Neo4j  │ │ • Graph-aware    │ │ • Improvement    │          │
│  └──────────────────┘ └──────────────────┘ └──────────────────┘          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                           DATA LAYER                                      │
├──────────────────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────┐  ┌────────────────────────────┐          │
│  │         Neo4j              │  │          Redis             │          │
│  │   (Graph Database)         │  │    (Cache/Session)         │          │
│  │                            │  │                            │          │
│  │  • Idea nodes              │  │  • RAG result caching      │          │
│  │  • Concept nodes           │  │  • Session state           │          │
│  │  • Technology nodes        │  │  • Query deduplication     │          │
│  │  • Platform nodes          │  │                            │          │
│  │  • RELATES_TO edges        │  │                            │          │
│  │  • USES edges              │  │                            │          │
│  │  • PART_OF edges           │  │                            │          │
│  └────────────────────────────┘  └────────────────────────────┘          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL SERVICES                                 │
├──────────────────────────────────────────────────────────────────────────┤
│  Google Gemini 2.0 Flash API                                             │
│  • Entity extraction from text                                           │
│  • Conversational responses                                              │
│  • Content generation and refinement                                     │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Backend Deep Dive

### Directory Structure

```
src/backend/
├── server.py                 # FastAPI application entry point
├── graph/
│   ├── builder.py           # LangGraph agent definitions and workflow
│   └── memory.py            # RAG implementation and graph search
├── services/
│   ├── neo4j_service.py     # Neo4j database operations
│   └── text_ingestion.py    # LLM-powered entity extraction
└── Dockerfile               # Container configuration
```

### Key Components

#### 1. LangGraph Agent System (`graph/builder.py`)

The heart of the application is a **StateGraph** that orchestrates multiple specialized agents:

```python
# Agent State Schema
class AgentState(TypedDict):
    messages: list           # Conversation history
    sender: str              # Current agent identifier
    next: str                # Next agent to invoke
    output: str              # Final response
    steps: list              # Processing steps for UI

# Graph Construction
workflow = StateGraph(AgentState)
workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("DataIngestor", data_ingestor_node)
workflow.add_node("GeneralChat", general_chat_node)
workflow.add_node("Generator", generator_node)
workflow.set_entry_point("Supervisor")
```

**Routing Logic:**
- `supervisor_node` - Analyzes message content and routes based on keywords
- Default route is `GeneralChat` for RAG-enabled conversations
- `"ingest this text:"` triggers `DataIngestor`
- `"refine"` or `"critique"` triggers `Generator`

#### 2. RAG Implementation (`graph/memory.py`)

The RAG system provides context-aware responses:

```python
def search_knowledge_graph(query: str, limit: int = 5) -> List[Dict]:
    """
    Searches Neo4j for nodes matching the query.
    Uses case-insensitive CONTAINS matching on node properties.
    """
    cypher = """
    MATCH (n)
    WHERE n.name CONTAINS $query 
       OR n.description CONTAINS $query
    RETURN n.name as name, 
           labels(n)[0] as type,
           n.description as description
    LIMIT $limit
    """
    return execute_query(cypher, {"query": query, "limit": limit})
```

#### 3. Entity Extraction (`services/text_ingestion.py`)

Uses Gemini LLM to extract structured knowledge:

```python
def extract_entities(text: str) -> Dict:
    """
    Extracts entities and relationships from unstructured text.
    
    Returns:
    {
        "nodes": [
            {"name": "...", "type": "Idea|Technology|Platform|Business", "description": "..."}
        ],
        "edges": [
            {"source": "...", "target": "...", "relationship": "RELATES_TO|USES|PART_OF"}
        ]
    }
    """
```

#### 4. Neo4j Service (`services/neo4j_service.py`)

Handles all graph database operations:

```python
# Key Functions
def save_nodes_and_edges(nodes: List, edges: List) -> Tuple[int, int]:
    """Saves extracted entities to Neo4j with MERGE to avoid duplicates."""

def get_full_graph() -> Dict:
    """Returns complete graph for frontend visualization."""

def search_nodes(query: str) -> List:
    """Full-text search across all node properties."""
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Process message through agent pipeline, returns SSE stream |
| `/api/graph` | GET | Retrieve full knowledge graph for visualization |
| `/health` | GET | Health check endpoint |

### SSE Event Format

```json
{
  "step": "Supervisor received input",
  "message": "Analyzing: What are the AI ideas?",
  "timestamp": 0.0,
  "details": {}
}
```

---

## Frontend Deep Dive

### Directory Structure

```
src/frontend/
├── src/
│   ├── App.tsx              # Main application component
│   ├── index.css            # Global styles
│   └── main.tsx             # Application entry point
├── index.html               # HTML template
├── package.json             # Dependencies
├── vite.config.ts           # Vite configuration
└── Dockerfile               # Container configuration
```

### Component Architecture

```
App
├── Header
│   └── Connection indicator (GeneralChat badge)
├── Main Layout (3-column)
│   ├── Left Panel: Chat Interface
│   │   ├── Welcome message
│   │   ├── Message list
│   │   │   ├── User messages
│   │   │   └── Assistant messages
│   │   └── Input form
│   ├── Center Panel: Processing Pipeline
│   │   └── Step list with timing
│   └── Right Panel: Knowledge Graph
│       ├── ForceGraph2D component
│       ├── Legend
│       └── Node/Link counts
```

### State Management

```typescript
interface AppState {
  messages: Array<{role: 'user' | 'assistant', content: string}>;
  input: string;
  loading: boolean;
  graphData: {nodes: Node[], links: Link[]};
  steps: Array<{step: string, message: string, timestamp: number}>;
}
```

### Graph Visualization

Using `react-force-graph-2d` with custom node rendering:

```typescript
// Node color by type
const nodeColors: Record<string, string> = {
  Idea: '#7C3AED',        // Purple
  Technology: '#3B82F6',  // Blue  
  Business: '#F59E0B',    // Yellow
  Platform: '#06B6D4',    // Cyan
  default: '#6B7280'      // Gray
};

// Node sizing by connections
nodeRelSize={6}
nodeVal={node => Math.max(1, node.connections || 1)}
```

---

## Testing

### Backend Tests

```bash
cd src/backend

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest test_ingestion.py -v
```

### Test Files

- `test_ingestion.py` - Tests for entity extraction
- `verify_graph.py` - Neo4j connection and data verification

### Frontend Tests

```bash
cd src/frontend

# Run tests
npm run test

# Run with coverage
npm run test:coverage
```

---

## Code Style

### Python (Backend)

- Follow **PEP 8** style guide
- Use **type hints** for function signatures
- Docstrings for all public functions
- Maximum line length: 100 characters

```python
def process_message(message: str, context: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Process an incoming message through the agent pipeline.
    
    Args:
        message: The user's input message
        context: Optional context from previous interactions
        
    Returns:
        Dictionary containing response and processing metadata
    """
    ...
```

### TypeScript (Frontend)

- Use **strict mode** TypeScript
- Prefer **functional components** with hooks
- Use **named exports** over default exports

```typescript
interface MessageProps {
  role: 'user' | 'assistant';
  content: string;
}

export function Message({ role, content }: MessageProps): JSX.Element {
  // ...
}
```

---

## Pull Request Process

### 1. Fork and Clone

```bash
git clone https://github.com/yourusername/lendraft.git
cd lendraft
git remote add upstream https://github.com/originalowner/lendraft.git
```

### 2. Create Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 3. Make Changes

- Write clean, documented code
- Add tests for new functionality
- Update documentation if needed

### 4. Test Your Changes

```bash
# Backend
cd src/backend && pytest

# Frontend
cd src/frontend && npm run test

# Full integration
docker compose up --build
```

### 5. Commit with Conventional Commits

```bash
git commit -m "feat: add new agent for summarization"
git commit -m "fix: resolve Neo4j connection timeout"
git commit -m "docs: update API documentation"
```

### 6. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub with:
- Clear description of changes
- Screenshots for UI changes
- Link to related issues

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| `NEO4J_URI` | Neo4j connection URI | `bolt://neo4j:7687` |
| `NEO4J_USER` | Neo4j username | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password | Required |
| `REDIS_HOST` | Redis hostname | `redis` |
| `REDIS_PORT` | Redis port | `6379` |

---

## Adding New Agents

To add a new specialized agent:

1. **Define the node function** in `graph/builder.py`:

```python
def my_new_agent_node(state: AgentState) -> dict:
    """Your agent logic here."""
    messages = state['messages']
    last_msg = messages[-1].content
    
    # Process and generate response
    response = "..."
    
    return {
        "output": response,
        "sender": "MyNewAgent",
        "next": "FINISH",
        "steps": state.get('steps', []) + [{
            "step": "MyNewAgent processing",
            "message": "Description of what happened",
            "timestamp": time.time()
        }]
    }
```

2. **Add to the graph** in `build_graph()`:

```python
workflow.add_node("MyNewAgent", my_new_agent_node)
workflow.add_edge("MyNewAgent", END)
```

3. **Update supervisor routing**:

```python
def supervisor_node(state: AgentState) -> dict:
    last_msg = state['messages'][-1].content.lower()
    
    if "my_keyword" in last_msg:
        return {"next": "MyNewAgent"}
    # ... existing routing
```

---

## Questions?

- Open an issue for bugs or feature requests
- Join discussions for architecture questions
- Tag maintainers for urgent issues

Happy contributing! 🚀
