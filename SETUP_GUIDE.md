"""
SETUP AND DEPLOYMENT GUIDE
Medical Research Assistant - Agentic RAG with LangGraph

This guide walks you through setting up and running the Medical Research Assistant
on your local machine for development and portfolio demonstration.
"""

# ============================================================================
# PREREQUISITES
# ============================================================================

"""
Required Software:
1. Python 3.11+ https://www.python.org/downloads/
2. Node.js 18+ https://nodejs.org/
3. Ollama https://ollama.ai/
4. MongoDB https://www.mongodb.com/try/download/community
5. Git https://git-scm.com/

System Requirements:
- RAM: 8GB minimum (for Ollama + Python + Node.js)
- Storage: 5GB for Ollama models + dependencies
- OS: Windows, macOS, or Linux
"""

# ============================================================================
# STEP 1: INSTALL OLLAMA
# ============================================================================

"""
Ollama provides a local, privacy-first LLM runtime.

1. Download from: https://ollama.ai/
2. Install the application
3. Open terminal and run:
   
   ollama pull llama2
   
   (This downloads the Llama 2 model ~3.8GB)
   
4. Start Ollama in another terminal:
   
   ollama serve
   
   You should see: "Listening on 127.0.0.1:11434"

IMPORTANT: Keep this terminal running while using the app!

For faster inference on slower machines, try:
   ollama pull neural-chat    # ~4GB, optimized for speed
"""

# ============================================================================
# STEP 2: SETUP BACKEND
# ============================================================================

"""
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\\Scripts\\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Edit .env file with your email and optional API keys:
# - NCBI_EMAIL: Your email (required for PubMed access)
# - LANGSMITH_API_KEY: Optional, for observability
# - OLLAMA_BASE_URL: Should be http://localhost:11434

# Run the FastAPI server
python main.py

Expected output:
✅ Medical Research Assistant API initialized
INFO:     Uvicorn running on http://0.0.0.0:8000
"""

# ============================================================================
# STEP 3: SETUP FRONTEND
# ============================================================================

"""
cd frontend

# Install Node dependencies
npm install

# Start development server
npm run dev

Expected output:
  VITE v... ready in ... ms
  
  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
"""

# ============================================================================
# STEP 4: TEST THE APPLICATION
# ============================================================================

"""
1. Open browser: http://localhost:5173
2. You should see the Medical Research Assistant UI
3. Try a search query:
   "What are the latest treatments for type 2 diabetes?"

Expected flow:
- Query sent to backend
- Retriever: Fetches ~20 articles from PubMed (/5-10 seconds)
- Grader: Filters and ranks articles (1-2 seconds)
- Summarizer: Generates report via Ollama (30-60 seconds depending on hardware)
- Results displayed with evidence library sidebar
"""

# ============================================================================
# ARCHITECTURE OVERVIEW
# ============================================================================

"""
┌─────────────────────────────────────────────────────────────────────────┐
│                    AGENTIC RAG ARCHITECTURE                             │
└─────────────────────────────────────────────────────────────────────────┘

FRONTEND (React + Vite + Tailwind)
├─ App.jsx: Main orchestrator
├─ ReasoningEngine: Displays AI report
├─ EvidenceLibrary: Shows graded sources
└─ SourceCard: Individual source details

         ↓ HTTP (FastAPI)

BACKEND (Python FastAPI + LangGraph)
├─ main.py: FastAPI server with /api/chat endpoint
├─ agents/graph.py: LangGraph state machine
│   ├─ Node 1: retriever (PubMed)
│   ├─ Node 2: grader (relevance filtering)
│   └─ Node 3: summarizer (Ollama LLM)
├─ tools/pubmed_retriever.py: Bio.Entrez integration
└─ core/config.py: LangSmith + configuration

         ↓ API + Query

EXTERNAL SERVICES
├─ PubMed (NCBI): Medical articles database
├─ Ollama (Local): Llama 2 LLM for synthesis
├─ LangSmith (Optional): Agent tracing & monitoring
└─ MongoDB (Optional): Session storage

KEY FEATURES:
✓ Deterministic: No API rate limits or OpenAI costs
✓ Portable: Runs on laptop without cloud dependencies
✓ Observable: Full LangSmith tracing integration
✓ Stateful: LangGraph for multi-step workflows
✓ Scalable: Async FastAPI + motor for MongoDB
"""

# ============================================================================
# PRODUCTION DEPLOYMENT
# ============================================================================

"""
For portfolio/production deployment:

1. Docker Deployment:
   
   docker-compose up -d
   
   This will spin up:
   - MongoDB container
   - FastAPI backend (port 8000)
   - React frontend (port 5173)

2. Environment Configuration:
   - Use .env file for secrets management
   - Set DEBUG=False for production
   - Configure CORS properly

3. Monitoring with LangSmith:
   - Add LANGSMITH_API_KEY to .env
   - View traces at https://smith.langchain.com
   - Monitor agent performance and errors

4. API Documentation:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc
"""

# ============================================================================
# TROUBLESHOOTING
# ============================================================================

"""
Issue: "Connection refused at http://localhost:11434"
Fix: Ensure Ollama is running with "ollama serve"

Issue: "NCBI request failed"
Fix: Add valid email to .env file (NCBI_EMAIL=your@email.com)

Issue: "Slow report generation"
Fix: Ollama inference is CPU-intensive
     - Try smaller model: ollama pull neural-chat
     - Allocate more RAM to VM
     - Use GPU if available

Issue: "ModuleNotFoundError: No module named 'Bio'"
Fix: Reinstall Python dependencies:
     pip install --upgrade biopython

Issue: Frontend can't reach backend
Fix: Check backend is running on port 8000
     Check CORS is properly configured
     Try: http://localhost:8000/health
"""

# ============================================================================
# PORTFOLIO DEMONSTRATION
# ============================================================================

"""
To showcase this project to recruiters:

1. Start all services:
   - Terminal 1: ollama serve
   - Terminal 2: cd backend && python main.py
   - Terminal 3: cd frontend && npm run dev

2. Open http://localhost:5173 in browser

3. Run demonstration queries:
   
   Query 1: "What are the latest treatments for type 2 diabetes?"
   Shows: Full workflow with 5-8 sources, AI synthesis
   
   Query 2: "How effective are mRNA vaccines for cancer?"
   Shows: Relevance grading (A/B/C grades), filtering
   
   Query 3: "COVID-19 long-term symptoms research"
   Shows: MeSH term matching, multi-source synthesis

4. Show LangSmith traces:
   - Open https://smith.langchain.com
   - View complete execution traces
   - Show node-by-node reasoning

5. Highlight code quality:
   - Professional docstrings
   - Type hints throughout
   - Error handling
   - Logging & observability
   - Clean architecture
"""

# ============================================================================
# RESOURCES & DOCUMENTATION
# ============================================================================

"""
Key Documentation:
- LangGraph: https://langchain-ai.github.io/langgraph/
- FastAPI: https://fastapi.tiangolo.com/
- Bio.Entrez: https://biopython.org/wiki/Documentation
- Ollama: https://github.com/ollama/ollama
- LangSmith: https://smith.langchain.com/

API References:
- PubMed E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25499/
- Ollama API: http://localhost:11434/api/
"""
