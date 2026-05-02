"""
Architecture & Design Patterns
Medical Research Assistant - Agentic RAG
"""

# ============================================================================
# DESIGN PATTERNS & DECISIONS
# ============================================================================

"""
## 1. STATE MANAGEMENT (TypedDict)

Why TypedDict over Pydantic for LangGraph state?
- LangGraph requires dict-like state objects
- TypedDict provides static typing without runtime overhead
- Easier serialization for persistence

Alternative (NOT used):
    class ResearchState(BaseModel): ...
    graph.invoke(initial_state.dict())  # Converts each time

Chosen:
    class ResearchState(TypedDict): ...
    graph.invoke(initial_state)  # Native dict compatibility
"""

# ============================================================================
# 2. NODE IMPLEMENTATION PATTERNS
# ============================================================================

"""
Each node follows a consistent pattern:

@traceable(name="node_name", project_name=settings.LANGSMITH_PROJECT)
def node_function(state: ResearchState) -> ResearchState:
    \"\"\"
    Docstring:
    - Purpose
    - Process steps
    - Input/Output
    \"\"\"
    
    # 1. Extract from state
    data = state["key"]
    
    # 2. Process
    result = process(data)
    
    # 3. Log progress
    logger.info(f"✅ Completed: {description}")
    
    # 4. Update state
    state["output_key"] = result
    state["reasoning_trace"].append({
        "node": "node_name",
        "key_metric": value
    })
    
    # 5. Return updated state
    return state

This pattern ensures:
✓ LangSmith tracing via @traceable decorator
✓ Proper state immutability
✓ Consistent logging
✓ Observable workflow execution
"""

# ============================================================================
# 3. ASYNC ARCHITECTURE
# ============================================================================

"""
FastAPI + Motor for async operations:

# Backend
app = FastAPI()  # Async framework
db = motor.AsyncClient()  # Async MongoDB

@app.post("/api/chat")
async def chat(request: ChatRequest):
    # Non-blocking I/O
    result = await execute_research_workflow(request.query)
    return result

# LangGraph runs synchronously inside FastAPI's thread pool
# FastAPI manages async context properly

Benefits:
✓ Non-blocking I/O (network calls to PubMed)
✓ Handles multiple concurrent requests
✓ Responsive UI during long-running workflows
✓ Proper resource cleanup with lifespan context
"""

# ============================================================================
# 4. ERROR HANDLING STRATEGY
# ============================================================================

"""
Three levels of error handling:

Level 1: Node-level try-except
    try:
        articles = retrieve_pubmed(query)
    except NetworkError as e:
        logger.error(f"PubMed unavailable: {e}")
        articles = []  # Continue with empty results
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise  # Fail the workflow

Level 2: Endpoint-level error handling
    try:
        result = await execute_research_workflow(query)
    except HTTPException:
        raise  # Re-raise HTTP errors
    except Exception as e:
        logger.error(f"Workflow failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

Level 3: App-level exception handlers
    @app.exception_handler(HTTPException)
    @app.exception_handler(Exception)
    -> Returns consistent error format

Benefits:
✓ Graceful degradation
✓ Consistent error responses
✓ Proper logging at each level
✓ User-friendly error messages
"""

# ============================================================================
# 5. RELEVANCE SCORING ALGORITHM
# ============================================================================

"""
Three-component weighted scoring:

score = 0.4 * title_match + 0.3 * abstract_match + 0.3 * mesh_match

Example calculation:
Query: "diabetes treatment"

Article 1:
  title_match = 1.0 (both terms in title)
  abstract_match = 0.8 (both terms in abstract)
  mesh_match = 0.5 (one term in MeSH)
  score = 0.4*1.0 + 0.3*0.8 + 0.3*0.5 = 0.79 → Grade B

Article 2:
  title_match = 0.5 (one term in title)
  abstract_match = 0.0 (neither term visible)
  mesh_match = 1.0 (both terms in MeSH)
  score = 0.4*0.5 + 0.3*0.0 + 0.3*1.0 = 0.50 → Grade C

Article 3:
  title_match = 1.0
  abstract_match = 1.0
  mesh_match = 1.0
  score = 0.4*1.0 + 0.3*1.0 + 0.3*1.0 = 1.0 → Grade A

Grading:
  ≥ 0.8 → A (Highly Relevant)
  ≥ 0.6 → B (Relevant)
  < 0.6 → C (Moderately Relevant) or filtered out

Benefits:
✓ Semantic relevance
✓ Handles abbreviations (via term splitting)
✓ Domain-specific ranking (MeSH terms)
✓ Tunable weights
"""

# ============================================================================
# 6. CONFIGURATION MANAGEMENT
# ============================================================================

"""
Single source of truth for configuration:

settings = get_settings()  # Cached singleton
- All config from environment variables
- Type-safe with Pydantic
- @lru_cache() for performance
- Settings validated at startup

No hardcoded values in code:
    # WRONG:
    url = "http://localhost:8000"
    
    # RIGHT:
    url = settings.OLLAMA_BASE_URL

Benefits:
✓ Twelve-factor app compliance
✓ Easy deployment to different environments
✓ Secrets never in code
✓ Type validation
"""

# ============================================================================
# 7. LOGGING STRATEGY
# ============================================================================

"""
Structured logging with prefixes for scannability:

logger.info(f"🔍 RETRIEVER NODE: Starting search for '{query}'")
logger.info(f"✅ Retrieved {len(articles)} articles")
logger.warning(f"⚠️  LangSmith API key not configured")
logger.error(f"❌ PubMed search failed: {e}")

Emojis used:
🔍 - Search/discovery
✅ - Success
⚠️  - Warning
❌ - Error
🤖 - AI/LLM
📊 - Data/metrics
🏗️  - Architecture/setup
💡 - Tips
📚 - Documentation
🚀 - Startup
🛑 - Shutdown

Benefits:
✓ Easy to scan logs
✓ Visual hierarchy
✓ Professional appearance
✓ Consistent across codebase
"""

# ============================================================================
# 8. TYPE HINTS & VALIDATION
# ============================================================================

"""
Pydantic models for API contracts:

from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=5, max_length=500)
    session_id: str = Field(default="")

Benefits:
✓ Type safety
✓ Runtime validation
✓ Automatic OpenAPI documentation
✓ Clear API contracts
✓ User feedback on invalid input

Example:
    POST /api/chat
    { "query": "" }  # Too short
    → {"detail": "String should have at least 5 characters"}
"""

# ============================================================================
# 9. DEPENDENCY INJECTION PATTERN
# ============================================================================

"""
Services provided via getter functions:

def get_pubmed_retriever() -> PubMedRetriever:
    global _retriever
    if "_retriever" not in globals():
        _retriever = PubMedRetriever()
    return _retriever

def get_research_graph():
    global _research_graph
    if "_research_graph" not in globals():
        _research_graph = create_research_graph()
    return _research_graph

Benefits:
✓ Lazy initialization
✓ Singleton pattern
✓ Easy to mock for testing
✓ Clean separation
✓ No global state pollution
"""

# ============================================================================
# 10. OBSERVABILITY (LangSmith Integration)
# ============================================================================

"""
Every node is automatically traced:

@traceable(name="retriever_node", project_name=settings.LANGSMITH_PROJECT)
def retriever_node(state):
    # Automatically captured:
    # - Inputs: state
    # - Outputs: returned state
    # - Execution time
    # - Errors/exceptions
    # - Child spans for nested calls

LangSmith dashboard shows:
├─ execute_research_workflow (parent)
│  ├─ retriever_node (10.5s)
│  │  └─ Entrez.esearch() call
│  ├─ grader_node (2.1s)
│  │  └─ scoring algorithm
│  └─ summarizer_node (45.3s)
│     └─ Ollama inference

Benefits:
✓ Production monitoring
✓ Performance debugging
✓ Error tracking
✓ Cost analysis
✓ Compliance/audit trail
"""

# ============================================================================
# 11. FRONTEND STATE MANAGEMENT
# ============================================================================

"""
React hooks for local state:

function App() {
  const [query, setQuery] = useState('');
  const [report, setReport] = useState('');
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (searchQuery) => {
    setLoading(true);
    try {
      const response = await fetch('/api/chat', {...});
      const data = await response.json();
      setReport(data.final_report);
      setSources(data.sources);
    } finally {
      setLoading(false);
    }
  };
}

Pattern:
✓ Query input → API call → State update → Re-render
✓ Loading states for UX feedback
✓ Error handling and display
✓ No external state management needed (React Context optional)
"""

# ============================================================================
# 12. SPLIT-PANE COMPONENT ARCHITECTURE
# ============================================================================

"""
Layout: LEFT SIDEBAR | CENTER PANE | RIGHT SIDEBAR

<App>
  <Sidebar>              # Navigation
    ├─ Branding
    ├─ Features
    └─ Settings
  
  <MainContent>          # Split pane
    <Header>
    <SearchBar>
    
    <SplitPane>
      <ReasoningEngine>  # Main content (70%)
        ├─ Query status
        └─ AI report
      
      <EvidenceLibrary>  # Sidebar (30%)
        ├─ Source stats
        ├─ Grade filters
        └─ SourceCards
</SplitPane>

Component hierarchy ensures:
✓ Efficient re-renders
✓ Clear responsibility boundaries
✓ Reusable components
✓ Responsive layout (Tailwind grid)
"""

# ============================================================================
# SCALABILITY CONSIDERATIONS
# ============================================================================

"""
Current: Single instance, ~5-10 concurrent users
To scale:

1. Horizontal Scaling
   - Add multiple FastAPI instances
   - Use load balancer (nginx/HAProxy)
   - Shared MongoDB for state

2. Caching
   - Redis for PubMed results cache
   - Cache Ollama model in memory
   - Frontend query result caching

3. Optimization
   - PubMed batch requests
   - Async LLM calls
   - Connection pooling (Motor)
   - CDN for frontend assets

4. Database
   - MongoDB replicas for HA
   - Sharding for large datasets
   - TTL indexes for session cleanup
"""

# ============================================================================
# PRODUCTION CHECKLIST
# ============================================================================

"""
Before going to production:

Backend:
  ☐ Set DEBUG=False
  ☐ Configure CORS for actual frontend domain
  ☐ Set up proper logging (not console)
  ☐ Configure database backups
  ☐ Set up monitoring/alerting
  ☐ Configure rate limiting
  ☐ SSL/TLS certificates
  ☐ Run security audit

Frontend:
  ☐ npm run build (production build)
  ☐ minification/bundling
  ☐ CDN deployment
  ☐ Gzip compression
  ☐ Cache headers
  ☐ Error boundary components

Observability:
  ☐ LangSmith configured
  ☐ Error tracking (Sentry optional)
  ☐ Performance monitoring
  ☐ Log aggregation (ELK optional)
  ☐ Uptime monitoring

Testing:
  ☐ Unit tests
  ☐ Integration tests
  ☐ Load testing
  ☐ Security testing
  ☐ Accessibility testing
"""
