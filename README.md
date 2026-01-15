<p align="center">
  <img src="docs/images/hero.png" alt="LangGraph Idea Incubator" width="100%">
</p>

<h1 align="center">🚀 LangGraph Idea Incubator</h1>

<p align="center">
  <strong>Transform your ideas into interconnected knowledge with AI-powered analysis</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#demo">Demo</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#contributing">Contributing</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/LangGraph-Multi--Agent-green?logo=langchain" alt="LangGraph">
  <img src="https://img.shields.io/badge/Neo4j-Graph%20DB-blue?logo=neo4j" alt="Neo4j">
  <img src="https://img.shields.io/badge/React-Frontend-61DAFB?logo=react" alt="React">
  <img src="https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker" alt="Docker">
</p>

---

## ✨ What is the Idea Incubator?

The **LangGraph Idea Incubator** is a revolutionary tool for entrepreneurs, researchers, and innovators who want to:

- 🧠 **Capture ideas** and automatically extract key concepts, technologies, and business contexts
- 🔗 **Discover hidden connections** between your ideas through an interactive knowledge graph
- 💬 **Chat with your ideas** using RAG-powered AI that understands your entire knowledge base
- 📊 **Visualize relationships** in real-time as your knowledge graph grows

Built on cutting-edge **LangGraph multi-agent architecture**, this application uses specialized AI agents working together to process, analyze, and connect your ideas.

---

## 🎯 Features

### 🤖 Multi-Agent Intelligence
Four specialized AI agents collaborate to process your ideas:
- **Supervisor** - Routes your requests to the right specialist
- **DataIngestor** - Extracts entities and builds knowledge graphs
- **GeneralChat** - RAG-enabled conversational AI with full graph access
- **Generator** - Creates refined, critiqued content

### 📊 Interactive Knowledge Graph
<p align="center">
  <img src="docs/images/chat-demo.png" alt="Chat Demo" width="90%">
</p>

- **Real-time visualization** of nodes and relationships
- **Color-coded categories**: Ideas (Purple), Technology (Blue), Business (Yellow), Platform (Cyan)
- **Dynamic physics simulation** for intuitive exploration
- **Node/Link counters** showing graph growth

### 💬 RAG-Powered Conversations
<p align="center">
  <img src="docs/images/ingestion-demo.png" alt="Ingestion Demo" width="90%">
</p>

- Ask questions about your stored ideas
- Get AI insights informed by your entire knowledge base
- Natural language processing of complex queries
- Context-aware responses using graph data

### ⚡ Processing Pipeline Visualization
Watch your ideas flow through the system:
- Live step-by-step processing view
- Timing information for each stage
- Routing decisions visible in real-time

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### One-Command Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/lendraft.git
cd lendraft

# Start all services
docker compose up --build
```

That's it! 🎉

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Neo4j Browser**: http://localhost:7474

---

## 📖 How It Works

### Adding Ideas
Simply type or paste your ideas:
```
Ingest this text: A marketplace for AI-generated music where creators 
can license unique compositions for their content, using blockchain 
for royalty distribution.
```

The system will:
1. **Extract entities** (concepts, technologies, platforms)
2. **Build relationships** between concepts
3. **Store in Neo4j** knowledge graph
4. **Update visualization** in real-time

### Asking Questions
Chat naturally with your knowledge base:
```
What do you know about fintech platforms?
How are AI and blockchain connected in my ideas?
What technologies appear most frequently?
```

### Agent Routing
The Supervisor automatically routes your requests:
- `"Ingest this text: ..."` → DataIngestor agent
- `"Refine..." / "Critique..."` → Generator agent
- General questions → GeneralChat (RAG-enabled)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React + Vite)                   │
│  ┌──────────────┐  ┌─────────────────┐  ┌───────────────────┐   │
│  │ Chat Panel   │  │ Pipeline View   │  │ Force-Graph View  │   │
│  └──────────────┘  └─────────────────┘  └───────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │ SSE
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI + LangGraph)                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Supervisor Agent                       │   │
│  │         (Routes to specialized agents)                    │   │
│  └──────────────────────────────────────────────────────────┘   │
│          │                    │                    │             │
│          ▼                    ▼                    ▼             │
│  ┌──────────────┐   ┌──────────────┐   ┌───────────────────┐    │
│  │ DataIngestor │   │ GeneralChat  │   │    Generator      │    │
│  │   Agent      │   │  (RAG)       │   │     Agent         │    │
│  └──────────────┘   └──────────────┘   └───────────────────┘    │
│          │                    │                                  │
│          ▼                    ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │            Neo4j Graph Database                          │    │
│  │     (Nodes: Ideas, Concepts, Technologies, etc.)         │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React 18, TypeScript, react-force-graph-2d, Vite |
| **Backend** | Python 3.10+, FastAPI, LangGraph, LangChain |
| **Database** | Neo4j 5.x (Graph Database) |
| **LLM** | Google Gemini 2.0 Flash |
| **Cache** | Redis (for RAG caching) |
| **Container** | Docker, Docker Compose |

---

## 📁 Project Structure

```
lendraft/
├── src/
│   ├── backend/
│   │   ├── graph/           # LangGraph agent definitions
│   │   │   ├── builder.py   # Agent nodes and graph construction
│   │   │   └── memory.py    # RAG and memory management
│   │   ├── services/        # Business logic
│   │   │   ├── neo4j_service.py      # Graph database operations
│   │   │   └── text_ingestion.py     # LLM entity extraction
│   │   └── server.py        # FastAPI endpoints
│   └── frontend/
│       └── src/
│           └── App.tsx      # React application
├── docker-compose.yml       # Container orchestration
├── docs/                    # Documentation and images
└── research/                # Research notes and ideas
```

---

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for:
- Development setup
- Architecture deep-dive
- Coding standards
- Pull request process

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [LangGraph](https://github.com/langchain-ai/langgraph) - Multi-agent orchestration
- [Neo4j](https://neo4j.com/) - Graph database
- [react-force-graph](https://github.com/vasturiano/react-force-graph) - Graph visualization

---

<p align="center">
  <strong>Built with ❤️ for idea enthusiasts everywhere</strong>
</p>

<p align="center">
  <a href="https://github.com/yourusername/lendraft/stargazers">⭐ Star us on GitHub!</a>
</p>
