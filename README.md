# 🏥 Medical Research Assistant

**Production-ready Agentic RAG prototype** powered by LangGraph, a hosted cloud LLM, and PubMed.

An intelligent research assistant that synthesizes medical literature using a three-stage LangGraph state machine: retrieval, relevance grading, and AI-powered summarization.

**Key Features:**
- 🔗 **Agentic RAG**: LangGraph state machine with 3 specialized nodes
- 🧠 **Hosted LLM**: Groq or another OpenAI-compatible provider for public deployment
- 📚 **PubMed Integration**: Bio.Entrez for direct medical literature access
- 🔍 **Intelligent Grading**: Semantic relevance scoring and filtering
- 📊 **Full Observability**: LangSmith tracing for node-by-node debugging
- ⚡ **High Performance**: Async FastAPI + Motor for MongoDB
- 🎨 **Professional UI**: React split-pane with Evidence Library sidebar

---

## 🚀 Quick Start (5 Minutes)

### Prerequisites
- **Python 3.11+** & **Node.js 18+**
- **MongoDB Atlas** account for storage
- **Groq API key** or another OpenAI-compatible hosted LLM key

### 1. Configure the hosted LLM
```bash
cd backend
echo "LLM_PROVIDER=openai-compatible" >> .env
echo "LLM_MODEL=llama-3.1-8b-instant" >> .env
echo "LLM_BASE_URL=https://api.groq.com/openai/v1" >> .env
echo "LLM_API_KEY=your_api_key_here" >> .env
```

### 2. Run Backend
```bash
# Terminal 2
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Edit .env with your email
echo "NCBI_EMAIL=your@email.com" >> .env
echo "MONGODB_URL=your_mongodb_atlas_uri" >> .env
echo "ALLOWED_ORIGINS=https://your-frontend.vercel.app" >> .env

python main.py
# Expected: "Uvicorn running on http://0.0.0.0:8000"
```

### 3. Run Frontend
```bash
# Terminal 3
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000/api" > .env
npm run dev
# Expected: "Local: http://localhost:5173"
```

### 4. Try It Out
Open http://localhost:5173 and search:
```
"What are the latest treatments for type 2 diabetes?"
```

---

## 🌐 Hosting Setup

### Recommended deployment split
- **Frontend:** Vercel
- **Backend:** Render
- **Storage:** MongoDB Atlas
- **LLM:** Groq or another hosted OpenAI-compatible API

### Backend environment variables
```env
LLM_PROVIDER=openai-compatible
LLM_MODEL=llama-3.1-8b-instant
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=your_key
MONGODB_URL=your_mongodb_atlas_uri
NCBI_EMAIL=your@email.com
ALLOWED_ORIGINS=https://your-frontend.vercel.app
```

### Frontend environment variables
```env
VITE_API_URL=https://your-render-backend.onrender.com/api
```

### Deploy flow
1. Create a MongoDB Atlas free cluster.
2. Deploy the backend from [render.yaml](render.yaml).
3. Deploy the `frontend/` directory to Vercel.
4. Set `VITE_API_URL` on Vercel to the Render backend URL.
5. Set `ALLOWED_ORIGINS` on Render to the Vercel frontend URL.

---

## 📁 Project Structure

```
med-research-assistant/
├── backend/                    # FastAPI + LangGraph
│   ├── app/
│   │   ├── agents/
│   │   │   └── graph.py       # ⭐ LangGraph state machine (3 nodes)
│   │   ├── tools/
│   │   │   └── pubmed_retriever.py  # Bio.Entrez integration
│   │   ├── db/
│   │   │   └── mongo.py       # MongoDB schemas
│   │   └── core/
│   │       └── config.py      # LangSmith + environment config
│   ├── main.py               # FastAPI /api/chat endpoint
│   ├── requirements.txt
│   ├── .env                  # Configuration
│   └── Dockerfile
├── frontend/                 # React + Vite + Tailwind
│   ├── src/
│   │   ├── components/
│   │   │   ├── ReasoningEngine.jsx    # AI report display
│   │   │   ├── EvidenceLibrary.jsx    # Graded sources sidebar
│   │   │   ├── SourceCard.jsx         # Individual source details
│   │   │   └── MarkdownRenderer.jsx   # Report formatting
│   │   ├── App.jsx           # Main split-pane layout
│   │   └── index.css         # Tailwind styling
│   ├── package.json
│   └── vite.config.js
├── SETUP_GUIDE.md           # Detailed setup instructions
├── docker-compose.yml       # Docker orchestration
└── README.md
```

---

## 🧠 LangGraph Architecture

### The 3-Node Agentic Workflow

```
START
  ↓
[Node 1: RETRIEVER]
  └─ PubMed search via Bio.Entrez
  └─ Fetch 20 articles with abstracts
  └─ Extract metadata (authors, journals, MeSH terms)
  ↓
[Node 2: GRADER]
  └─ Calculate semantic relevance scores
  └─ Filter articles with score ≥ 0.5
  └─ Assign quality grades: A (Highly Relevant), B (Relevant), C (Moderate)
  └─ Rank top 10 sources
  ↓
[Node 3: SUMMARIZER]
  └─ Pass top 5 sources to Ollama (Llama 2)
  └─ Generate structured medical report
  └─ Synthesis includes: Executive Summary, Key Findings, Clinical Implications
  └─ Append proper citations [1], [2], etc.
  ↓
END

Return: {
  "final_report": "...",      # AI-generated synthesis
  "graded_sources": [{...}],  # Ranked sources with grades
  "reasoning_trace": [{...}]  # Node execution details
}
```

### Code Highlights

**Graph Setup** (backend/app/agents/graph.py):
```python
# Define state transitions
graph = StateGraph(ResearchState)
graph.add_node("retriever", retriever_node)
graph.add_node("grader", grader_node)
graph.add_node("summarizer", summarizer_node)

# Wire edges
graph.add_edge("retriever", "grader")
graph.add_edge("grader", "summarizer")
graph.add_edge("summarizer", END)

# Compile and execute
compiled_graph = graph.compile()
final_state = compiled_graph.invoke(initial_state)
```

**Node Tracing with LangSmith**:
```python
@traceable(name="retriever_node", project_name=...)
def retriever_node(state: ResearchState) -> ResearchState:
    """Automatically traced in LangSmith"""
    # Node logic...
```

---

## 🔌 API Endpoints

### POST `/api/chat`
Execute the full research workflow.

**Request:**
```json
{
  "query": "What are the latest treatments for type 2 diabetes?"
}
```

**Response:**
```json
{
  "query": "What are the latest treatments for type 2 diabetes?",
  "final_report": "## Executive Summary\n...[full medical report]...",
  "sources": [
    {
      "pmid": "12345678",
      "title": "Efficacy of SGLT2 Inhibitors...",
      "authors": ["Smith", "Johnson", "Lee"],
      "published_date": "2024-01-15",
      "journal": "The Lancet",
      "mesh_terms": ["Diabetes Mellitus, Type 2", "Hypoglycemic Agents"],
      "relevance_score": 0.92,
      "grade": "A (Highly Relevant)",
      "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
      "source": "PubMed"
    }
    // ... more sources
  ],
  "reasoning_trace": [
    {
      "node": "retriever",
      "articles_found": 18,
      "query": "..."
    },
    {
      "node": "grader",
      "articles_graded": 10,
      "threshold": 0.5,
      "top_3_relevance": [0.92, 0.88, 0.85]
    },
    {
      "node": "summarizer",
      "status": "success",
      "sources_cited": 5,
      "model": "llama2"
    }
  ],
  "model_used": "llama2"
}
```

### GET `/health`
Health check endpoint.

### GET `/config`
Get current configuration (non-sensitive).

---

## 🔍 Frontend Features

### Split-Pane Layout
```
┌─────────────────────────────────────────────────────────────┐
│ SIDEBAR                │ MAIN CONTENT AREA                  │
│ ├─ Navigation          │ ├─ Search Bar                      │
│ ├─ New Research        │ ├─ Reasoning Engine                │
│ ├─ Recent Searches     │ │  ├─ Workflow progress            │
│ ├─ Saved Results       │ │  └─ AI-generated report          │
│ └─ Features List       │ └─ (Left pane)                     │
│                        │                        EVIDENCE     │
│                        │                        LIBRARY      │
│                        │                        SIDEBAR      │
│                        │                        ├─ Stats    │
│                        │                        ├─ Filters  │
│                        │                        └─ Sources  │
└─────────────────────────────────────────────────────────────┘
```

### Components
- **ReasoningEngine**: Displays AI report with progress tracking
- **EvidenceLibrary**: Shows graded sources with filter tabs (A/B/C)
- **SourceCard**: Expandable source details with relevance scores
- **MarkdownRenderer**: Renders report with proper citation formatting

---

## 🛠️ Configuration

### Backend .env
```env
# Ollama (Local LLM)
OLLAMA_MODEL=llama2
OLLAMA_BASE_URL=http://localhost:11434

# PubMed (NCBI)
NCBI_EMAIL=your@email.com
NCBI_API_KEY=                    # Optional for higher rate limits

# LangSmith (Optional observability)
LANGSMITH_API_KEY=              # Leave empty to disable
LANGSMITH_PROJECT=medical-research-assistant

# MongoDB (Optional session storage)
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=medical_research

# Debugging
DEBUG=False
LOG_LEVEL=INFO
```

---

## 📊 Observability with LangSmith

All agent nodes are automatically traced:

1. **Enable**: Add `LANGSMITH_API_KEY` to `.env`
2. **View Traces**: https://smith.langchain.com
3. **Monitor**: Node execution time, token usage, errors

**What's Traced:**
- ✅ Retriever node (PubMed search)
- ✅ Grader node (relevance scoring)
- ✅ Summarizer node (LLM inference)
- ✅ Complete workflow execution

---

## 💡 Why This Architecture

### For Recruiters
This project demonstrates:
1. **Agentic Pattern**: Multi-step state machines, not simple chains
2. **Domain Expertise**: Using Bio.Entrez for specialized scientific APIs
3. **Production Code**: Professional patterns, error handling, observability
4. **Portability**: No expensive API keys needed (local Ollama)
5. **Full Stack**: FastAPI backend + React frontend + async MongoDB

### Advantages
- **Cost**: $0/month (vs. OpenAI API)
- **Privacy**: All processing local or via NCBI (no proprietary LLM)
- **Control**: Complete visibility into reasoning
- **Learning**: See real Agentic RAG in action

---

## 🐳 Docker Deployment

```bash
# Build and run everything
docker-compose up -d

# Access services
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# MongoDB: localhost:27017
```

---

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v --cov=app
```

### Frontend
```bash
cd frontend
npm run lint
```

---

## 📚 Key Technologies

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **LLM** | Ollama (Llama 2) | Local reasoning engine |
| **Workflow** | LangGraph | State machine orchestration |
| **Framework** | FastAPI | High-performance async API |
| **Data Science** | Bio.Entrez | PubMed API integration |
| **Database** | MongoDB | Session storage (optional) |
| **Frontend** | React + Vite | Fast, responsive UI |
| **Styling** | Tailwind CSS | Utility-first CSS |
| **Monitoring** | LangSmith | Agent observability |

---

## 📝 Code Quality

- **Type Hints**: 100% type coverage
- **Docstrings**: Module-level and function docstrings
- **Error Handling**: Comprehensive exception handling
- **Logging**: Structured logging throughout
- **Comments**: Professional inline documentation
- **Architecture**: Clean separation of concerns

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest tests/ -v`
5. Submit a pull request

---

## 📞 Support & Resources

- **Detailed Setup**: See [SETUP_GUIDE.md](./SETUP_GUIDE.md)
- **LangGraph Docs**: https://langchain-ai.github.io/langgraph/
- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Bio.Entrez Guide**: https://biopython.org/wiki/Documentation
- **Ollama Repository**: https://github.com/ollama/ollama

---

## 📄 License

MIT License - Feel free to use this project for personal or commercial purposes.

---

**Built with ❤️ as a production-ready portfolio project**

*Demonstrating advanced AI engineering, full-stack development, and domain expertise in medical research tools.*
