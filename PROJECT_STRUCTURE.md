"""
PROJECT STRUCTURE & FILE GUIDE
Medical Research Assistant - Agentic RAG

Quick reference for navigating the codebase.
"""

# ============================================================================
# ROOT DIRECTORY
# ============================================================================

"""
med-research-assistant/
├── backend/                        # FastAPI + LangGraph backend
├── frontend/                       # React + Vite frontend
├── notebooks/                      # Jupyter notebooks
├── scripts/                        # Utility scripts
├── docker-compose.yml             # Docker orchestration
├── README.md                       # Main documentation
├── SETUP_GUIDE.md                # Detailed setup instructions
├── ARCHITECTURE.md               # Design patterns & architecture
└── PROJECT_STRUCTURE.md          # This file
"""

# ============================================================================
# BACKEND DIRECTORY
# ============================================================================

"""
backend/
├── main.py                        ⭐ FastAPI server entry point
│   - Creates FastAPI app
│   - Defines /api/chat endpoint
│   - Configures CORS & middleware
│   - Lifespan management
│
├── requirements.txt               # Python dependencies
│   - LangGraph, FastAPI, Motor, Bio.Entrez, Ollama
│
├── .env                           # Configuration (DO NOT COMMIT)
│   - OLLAMA_MODEL, OLLAMA_BASE_URL
│   - NCBI_EMAIL, LANGSMITH_API_KEY
│   - MONGODB_URL
│
├── Dockerfile                     # Container definition
│   - Multi-stage build
│   - Health checks
│   - Port 8000 exposed
│
└── app/
    ├── __init__.py               # Package marker
    │
    ├── agents/                   # 🧠 LangGraph Workflows
    │   ├── __init__.py
    │   └── graph.py             ⭐ CORE: 3-node research workflow
    │       - retriever_node()     [Node 1] Fetch PubMed abstracts
    │       - grader_node()        [Node 2] Filter & rank by relevance
    │       - summarizer_node()    [Node 3] Generate AI report
    │       - execute_research_workflow()
    │       - create_research_graph()
    │       - ResearchState (TypedDict)
    │
    ├── tools/                    # 🛠️ External APIs
    │   ├── __init__.py
    │   └── pubmed_retriever.py  ⭐ CORE: Bio.Entrez integration
    │       - PubMedArticle (data model)
    │       - PubMedRetriever (main class)
    │       - search() (PubMed search)
    │       - fetch_details() (Get article metadata)
    │       - retrieve() (Full workflow)
    │
    ├── db/                       # 💾 Database Layer
    │   ├── __init__.py
    │   └── mongo.py             # MongoDB connection & schemas
    │       - ChatMessage (Pydantic model)
    │       - ResearchSession (Pydantic model)
    │       - MongoDBManager (Async connection)
    │
    ├── chains/                   # 🔗 Prompt Templates
    │   └── __init__.py
    │       (To be implemented: specialized prompts)
    │
    ├── core/                     # ⚙️ Configuration
    │   ├── __init__.py
    │   └── config.py            ⭐ Settings & LangSmith setup
    │       - Settings (Pydantic config)
    │       - get_settings() (singleton)
    │       - configure_langsmith()
    │       - log_startup_info()
    │
    └── tests/                    # 🧪 Tests
        ├── __init__.py
        └── test_agents.py       # Unit & integration tests
            - TestRelevanceScoring
            - TestGradeAssignment
            - TestPubMedRetriever
            - TestLangGraphWorkflow
            - TestIntegration
"""

# ============================================================================
# FRONTEND DIRECTORY
# ============================================================================

"""
frontend/
├── package.json                  # Node dependencies
│   - react, vite, tailwind, lucide-react, axios
│
├── vite.config.js               # Vite configuration
│   - React plugin
│   - API proxy to localhost:8000
│
├── tailwind.config.js           # Tailwind CSS config
│
├── postcss.config.js            # PostCSS config
│
├── index.html                   # HTML entry point
│
└── src/
    ├── main.jsx                 # React app entry
    ├── index.css                # Global styles + Tailwind directives
    ├── App.jsx                  ⭐ Main component
    │   - Split-pane layout
    │   - State management (query, report, sources, loading)
    │   - Calls /api/chat endpoint
    │
    └── components/
        ├── Sidebar.jsx          # Navigation sidebar
        │   - Branding
        │   - Features list
        │   - Settings link
        │
        ├── SearchBar.jsx        # Search input component
        │   - Query validation
        │   - Loading state
        │   - Icon from lucide-react
        │
        ├── ReasoningEngine.jsx  ⭐ Main content pane
        │   - Displays AI report
        │   - Progress indicators
        │   - Workflow trace visualization
        │   - Markdown rendering
        │
        ├── EvidenceLibrary.jsx  ⭐ Right sidebar
        │   - Displays graded sources
        │   - Grade filtering (A/B/C)
        │   - Source statistics
        │   - Shows loading state
        │
        ├── SourceCard.jsx       # Individual source component
        │   - Expandable details
        │   - Relevance score bar
        │   - Links to PubMed/Full text
        │   - Grade badge
        │   - MeSH terms display
        │
        ├── MarkdownRenderer.jsx # Renders markdown content
        │   - Converts to React components
        │   - Renders citations [1], [2]
        │   - Formats headings, lists, paragraphs
        │
        └── hooks/
            └── useAPI.js        # Custom API hook
                - fetchResearch()
                - fetchTrials()
                - Error handling
"""

# ============================================================================
# PROJECT CONFIGURATION FILES
# ============================================================================

"""
Root Configuration:

docker-compose.yml
  - Services: mongodb, backend, frontend
  - Volume binds
  - Environment variables
  - Network configuration

README.md
  - Project overview
  - Features
  - Architecture diagram
  - Quick start
  - API documentation

SETUP_GUIDE.md
  - Detailed installation
  - Ollama setup
  - Backend setup
  - Frontend setup
  - Troubleshooting
  - Portfolio presentation

ARCHITECTURE.md
  - Design patterns
  - State management
  - Error handling
  - Relevance algorithm
  - Scaling considerations
  - Production checklist

PROJECT_STRUCTURE.md (this file)
  - File guide
  - Component descriptions
  - Entry points
"""

# ============================================================================
# KEY ENTRY POINTS
# ============================================================================

"""
Start Here for Different Tasks:

📖 Learning the project:
   1. README.md - Get overview
   2. ARCHITECTURE.md - Understand design
   3. backend/app/agents/graph.py - See core logic

🚀 Running the project:
   1. SETUP_GUIDE.md - Follow setup steps
   2. quickstart.sh - Run automated setup
   3. backend/main.py - Start backend
   4. frontend/src/App.jsx - Start frontend

🔧 Contributing code:
   1. backend/app/agents/graph.py - Modify workflow
   2. backend/app/tools/pubmed_retriever.py - Change data source
   3. frontend/src/components/ - Update UI
   4. backend/tests/test_agents.py - Add tests

📊 Observability:
   1. backend/app/core/config.py - Configure LangSmith
   2. backend/app/agents/graph.py - See @traceable decorators
   3. https://smith.langchain.com - View traces

🐛 Debugging:
   1. backend/app/core/config.py - Enable DEBUG=True
   2. backend/tests/test_agents.py - Run tests
   3. browser DevTools - Frontend debugging
   4. LangSmith dashboard - Workflow tracing
"""

# ============================================================================
# DATA FLOW DIAGRAM
# ============================================================================

"""
User Input → API Request → Workflow → Response → UI Update

1. USER INTERACTION (Frontend)
   ┌─────────────────────────┐
   │ User types query        │
   │ "What is diabetes?"     │
   └────────────┬────────────┘
                │
                ↓
   ┌─────────────────────────┐
   │ SearchBar component     │
   │ onSearch(query)         │
   └────────────┬────────────┘
                │
                ↓
   ┌─────────────────────────┐
   │ App.handleSearch()      │
   │ POST /api/chat          │
   └────────────┬────────────┘

2. API REQUEST (Backend)
                │
                ↓
   ┌─────────────────────────┐
   │ FastAPI endpoint        │
   │ /api/chat               │
   │ receive ChatRequest     │
   └────────────┬────────────┘
                │
                ↓
   ┌─────────────────────────┐
   │ execute_research_        │
   │ workflow(query)         │
   └────────────┬────────────┘

3. LANGGRAPH EXECUTION (Backend)
                │
        ┌───────┴───────┐
        │               │
        ↓               ↓
   ┌──────────┐    ┌──────────┐
   │Retriever │    │ Grader   │
   │  Node    │───→│  Node    │
   └──────────┘    └────┬─────┘
        ↓               │
    PubMed API          ↓
   fetch abstracts   Score ≥0.5
   (10-15 articles)  Filter to 10
                        │
                        ↓
                    ┌──────────┐
                    │Summarizer│
                    │  Node    │
                    └────┬─────┘
                        │
                    Ollama LLM
                 Generate report
                        │

4. API RESPONSE (Backend)
                ↓
   ┌─────────────────────────┐
   │ ChatResponse object     │
   │ ├─ final_report        │
   │ ├─ sources (10 items)  │
   │ └─ reasoning_trace     │
   └────────────┬────────────┘
                │
           JSON response
                │

5. UI UPDATE (Frontend)
                ↓
   ┌─────────────────────────┐
   │ App state updates       │
   │ setReport()             │
   │ setSources()            │
   │ setLoading(false)       │
   └────────────┬────────────┘
                │
        Component re-render
                │
   ┌────────────┴────────────┐
   │                         │
   ↓                         ↓
┌──────────────┐    ┌──────────────┐
│ReasoningEngine   │EvidenceLibrary│
│Displays report   │Displays sources
└──────────────┘    └──────────────┘
"""

# ============================================================================
# FILE DEPENDENCIES
# ============================================================================

"""
Dependency Graph (Simplified):

main.py
  ├─ app.agents.graph (execute_research_workflow)
  │   ├─ app.tools.pubmed_retriever (PubMedRetriever)
  │   ├─ langchain_ollama (OllamaLLM)
  │   ├─ langgraph (StateGraph)
  │   └─ app.core.config (settings, LangSmith)
  │
  ├─ app.core.config (get_settings, configure_langsmith)
  │
  ├─ app.db.mongo (MongoDBManager) [optional]
  │
  └─ fastapi (FastAPI, HTTPException)

frontend/App.jsx
  ├─ components/Sidebar
  ├─ components/SearchBar
  ├─ components/ReasoningEngine
  │   └─ components/MarkdownRenderer
  ├─ components/EvidenceLibrary
  │   └─ components/SourceCard
  └─ hooks/useAPI (axios)

No circular dependencies ✓
Clean architecture ✓
"""

# ============================================================================
# FILE SIZE & COMPLEXITY REFERENCE
# ============================================================================

"""
Backend Files:

backend/main.py                    ~350 lines  (FastAPI server)
backend/app/agents/graph.py       ~400 lines  (LangGraph + 3 nodes)
backend/app/tools/pubmed_retriever.py ~350 lines (Bio.Entrez wrapper)
backend/app/core/config.py        ~100 lines  (Configuration)
backend/app/db/mongo.py           ~100 lines  (MongoDB setup)
backend/tests/test_agents.py      ~250 lines  (Test suite)

Frontend Files:

frontend/src/App.jsx              ~80 lines   (Main component)
frontend/src/components/Sidebar.jsx           ~60 lines
frontend/src/components/SearchBar.jsx         ~40 lines
frontend/src/components/ReasoningEngine.jsx   ~100 lines
frontend/src/components/EvidenceLibrary.jsx   ~130 lines
frontend/src/components/SourceCard.jsx        ~150 lines
frontend/src/components/MarkdownRenderer.jsx  ~80 lines

Total Production Code: ~1,900 lines
(Excludes documentation, tests, config)
"""

# ============================================================================
# QUICK NAVIGATION
# ============================================================================

"""
To quickly find code:

Q: How does PubMed retrieval work?
A: backend/app/tools/pubmed_retriever.py (class PubMedRetriever)

Q: How are articles graded?
A: backend/app/agents/graph.py (_calculate_relevance_score function)

Q: How does the API work?
A: backend/main.py (FastAPI endpoints)

Q: How is the UI laid out?
A: frontend/src/App.jsx (split-pane structure)

Q: Where are sources displayed?
A: frontend/src/components/EvidenceLibrary.jsx

Q: Where is the report displayed?
A: frontend/src/components/ReasoningEngine.jsx

Q: How is configuration managed?
A: backend/app/core/config.py (Settings class)

Q: How is observability set up?
A: backend/app/core/config.py (configure_langsmith function)

Q: Where are tests?
A: backend/tests/test_agents.py
"""
