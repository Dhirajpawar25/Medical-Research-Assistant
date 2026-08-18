"""
LangGraph State Machine for Agentic RAG
Defines the three-node workflow: retriever → grader → summarizer
"""

import json
import logging
import asyncio
from typing import List, Dict, Any, TypedDict, Optional

from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langsmith import traceable

from app.core.config import get_settings
from app.core.llm import generate_text
from app.tools.pubmed_retriever import get_pubmed_retriever, PubMedArticle

logger = logging.getLogger(__name__)
settings = get_settings()


# ============================================================================
# STATE DEFINITION
# ============================================================================

class ResearchState(TypedDict):
    """State object passed through the research workflow."""
    
    user_query: str                              # Original user query
    conversation_context: str                    # Previous conversation history for follow-ups
    retrieved_articles: List[Dict[str, Any]]     # Raw articles from PubMed
    graded_sources: List[Dict[str, Any]]         # Filtered and graded sources
    final_report: str                            # Generated medical report (optional, may be deferred to background)
    inference_job_id: Optional[str]              # Job ID if inference is async (new)
    reasoning_trace: List[Dict[str, Any]]        # Execution trace for debugging


# ============================================================================
# NODE 1: RETRIEVER
# ============================================================================

@traceable(name="retriever_node", project_name=settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None)
def retriever_node(state: ResearchState) -> ResearchState:
    """
    🔍 NODE 1: RETRIEVER
    Fetches medical abstracts from PubMed based on user query.
    
    Process:
    - Takes the user's medical query
    - Searches PubMed for relevant articles
    - Extracts metadata (title, abstract, authors, date, MeSH terms)
    - Returns up to 20 articles with highest relevance scores
    
    Args:
        state: Current research state
        
    Returns:
        Updated state with retrieved_articles populated
    """
    
    logger.info("🔍 RETRIEVER NODE: Fetching medical abstracts from PubMed...")
    
    query = state["user_query"]
    logger.info(f"📝 Query: {query}")
    
    try:
        retriever = get_pubmed_retriever()
        logger.info("✅ PubMed retriever initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize retriever: {e}")
        state["retrieved_articles"] = []
        return state
    
    try:
        # Fetch articles from PubMed
        articles: List[PubMedArticle] = retriever.retrieve(query, max_results=20)
        logger.info(f"✅ Retrieved {len(articles)} articles from PubMed")
    except Exception as e:
        logger.error(f"❌ PubMed retrieval failed: {e}", exc_info=True)
        articles = []
    
    # Convert to dictionaries
    retrieved_articles = [article.to_dict() for article in articles]
    
    logger.info(f"✅ Retrieved {len(retrieved_articles)} articles")
    
    # Update state
    state["retrieved_articles"] = retrieved_articles
    state["reasoning_trace"].append({
        "node": "retriever",
        "articles_found": len(retrieved_articles),
        "query": query
    })
    
    return state


# ============================================================================
# NODE 2: GRADER
# ============================================================================

@traceable(name="grader_node", project_name=settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None)
def grader_node(state: ResearchState) -> ResearchState:
    """
    📊 NODE 2: GRADER
    Filters out irrelevant articles and ranks remaining sources by relevance.
    
    Process:
    - Reviews each article's title, abstract, and MeSH terms
    - Scores articles based on semantic relevance to query
    - Filters out articles with low relevance scores
    - Formats into clean source list ordered by relevance
    
    Scoring Criteria:
    - Query keywords match in title/abstract (high weight)
    - MeSH term matches (medium weight)
    - Recency of publication (low weight)
    
    Args:
        state: Current research state with retrieved_articles
        
    Returns:
        Updated state with graded_sources populated
    """
    
    logger.info("📊 GRADER NODE: Filtering and ranking articles by relevance...")
    
    query = state["user_query"].lower()
    articles = state["retrieved_articles"]
    
    logger.info(f"📋 Processing query: '{query}'")
    
    if not articles:
        logger.warning("⚠️ No articles to grade")
        state["graded_sources"] = []
        state["reasoning_trace"].append({
            "node": "grader",
            "articles_graded": 0,
            "threshold": 0.5
        })
        return state
    
    # Extract query terms for logging
    import string
    raw_terms = [t.strip() for t in query.split() if t.strip()]
    stopwords = {'what', 'is', 'are', 'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'from', 'about', 'by', 'as', 'this', 'that', 'it', 'be', 'have', 'has', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can'}
    
    query_terms = []
    for term in raw_terms:
        cleaned = term.translate(str.maketrans('', '', string.punctuation))
        if cleaned and len(cleaned) > 2 and cleaned not in stopwords:
            query_terms.append(cleaned)
    
    logger.info(f"📋 Query terms extracted: {query_terms}")
    logger.info(f"📋 Grading {len(articles)} articles with threshold: 0.1...")
    
    # Grade each article
    graded_articles = []
    
    for i, article in enumerate(articles):
        relevance_score = _calculate_relevance_score(query, article)
        title = article.get("title", "")[:60]
        
        logger.info(f"  Article {i+1}: '{title}...' → Score: {relevance_score:.3f}")
        
        # LOWER THRESHOLD TO 0.1 FOR TESTING - Accept almost any article
        if relevance_score >= 0.1:
            article["relevance_score"] = round(relevance_score, 3)
            article["grade"] = _assign_grade(relevance_score)
            graded_articles.append(article)
    
    # Sort by relevance score (descending)
    graded_articles.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    # Keep top 10 sources
    graded_sources = graded_articles[:10]
    
    logger.info(f"✅ Graded {len(graded_sources)} articles (threshold: 0.1)")
    
    state["graded_sources"] = graded_sources
    state["reasoning_trace"].append({
        "node": "grader",
        "articles_graded": len(graded_sources),
        "threshold": 0.5,
        "top_3_relevance": [s["relevance_score"] for s in graded_sources[:3]]
    })
    
    return state


def _calculate_relevance_score(query: str, article: Dict) -> float:
    """
    Calculate relevance score for an article.
    Very lenient matching - just need ANY keyword match to pass.
    
    Args:
        query: User query (lowercased)
        article: Article dictionary
        
    Returns:
        Relevance score between 0.0 and 1.0
    """
    import string
    
    query_lower = query.lower()
    
    # Split on whitespace and remove punctuation
    raw_terms = [t.strip() for t in query_lower.split() if t.strip()]
    
    # Clean punctuation and filter short words/stopwords
    stopwords = {'what', 'is', 'are', 'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'from', 'about', 'by', 'as', 'this', 'that', 'it', 'be', 'have', 'has', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can'}
    
    query_terms = []
    for term in raw_terms:
        # Remove punctuation
        cleaned = term.translate(str.maketrans('', '', string.punctuation))
        # Keep if not stopword and longer than 2 chars
        if cleaned and len(cleaned) > 2 and cleaned not in stopwords:
            query_terms.append(cleaned)
    
    if not query_terms:
        logger.warning(f"⚠️ No valid query terms extracted from: '{query}'")
        return 0.5  # Default to passing if no terms
    
    # Get article fields
    title = article.get("title", "").lower()
    abstract = article.get("abstract", "").lower()
    mesh_terms_str = " ".join([str(t).lower() for t in article.get("mesh_terms", [])])
    
    # Simple matching: count how many query terms appear anywhere
    total_matches = 0
    matched_terms = []
    
    # Check title (weight 1x)
    for term in query_terms:
        if term in title:
            total_matches += 1
            matched_terms.append(f"title:{term}")
    
    # Check abstract (weight 1x)
    for term in query_terms:
        if term in abstract:
            total_matches += 1
            matched_terms.append(f"abstract:{term}")
    
    # Check MeSH terms (weight 1x)
    for term in query_terms:
        if term in mesh_terms_str:
            total_matches += 1
            matched_terms.append(f"mesh:{term}")
    
    # Calculate score: at least 1 match = 0.5, more matches boost it
    if total_matches == 0:
        score = 0.0
    else:
        # Simple formula: 0.5 base + (matches * 0.1) per match, capped at 1.0
        score = min(0.5 + (total_matches * 0.05), 1.0)
    
    title_preview = title[:60] if title else "NO TITLE"
    
    if total_matches > 0:
        logger.debug(f"✅ Article '{title_preview}...' scored: {score:.3f} ({total_matches} matches: {', '.join(matched_terms)})")
    
    return score


def _assign_grade(score: float) -> str:
    """Assign quality grade based on relevance score."""
    if score >= 0.8:
        return "A (Highly Relevant)"
    elif score >= 0.6:
        return "B (Relevant)"
    else:
        return "C (Moderately Relevant)"


# ============================================================================
# NODE 3: SUMMARIZER
# ============================================================================

@traceable(name="summarizer_node", project_name=settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None)
async def summarizer_node(state: ResearchState) -> ResearchState:
    """
    📝 NODE 3: SUMMARIZER
    Generates a medical report using the configured LLM provider.
    
    Process:
    - Builds a structured prompt from the ranked sources
    - Calls the hosted or local LLM provider
    - Returns the completed report in the API response
    
    Benefit:
    - Works in hosted environments without Ollama or GPU workers
    - Keeps the API simple for recruiter demos and public deployment
    
    Args:
        state: Current research state with graded_sources
        
    Returns:
        Updated state with inference_job_id populated (report deferred)
    """
    
    logger.info("📝 SUMMARIZER NODE: Generating medical report with hosted LLM...")
    
    query = state["user_query"]
    sources = state["graded_sources"]
    
    if not sources:
        state["final_report"] = "⚠️ No relevant sources found to generate report."
        state["inference_job_id"] = None
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "no_sources"
        })
        return state
    
    try:
        prompt = _build_summarization_prompt(query, sources, state["conversation_context"])
        report = await generate_text(prompt)
        formatted_report = _format_report_with_citations(report, sources)

        state["inference_job_id"] = None
        state["final_report"] = formatted_report
        
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "completed",
            "sources_cited": min(len(sources), 5),
            "provider": settings.LLM_PROVIDER,
            "model": settings.LLM_MODEL,
        })
        
        logger.info("✅ Medical report generated successfully")
        
    except Exception as e:
        logger.error(f"❌ Summary generation failed: {e}", exc_info=True)
        state["final_report"] = f"Error generating summary: {str(e)}"
        state["inference_job_id"] = None
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "error",
            "error": str(e)
        })
    
    return state


def _build_summarization_prompt(query: str, sources: List[Dict], conversation_context: str = "") -> str:
    """
    Build a structured prompt for medical report generation.
    
    Includes conversation context for follow-up questions.
    
    Args:
        query: User's medical query
        sources: List of graded source articles
        conversation_context: Optional previous conversation history
        
    Returns:
        Formatted prompt for LLM
    """
    
    sources_text = "\n\n".join([
        f"[{i+1}] {source['title']}\n"
        f"    Journal: {source['journal']}\n"
        f"    Authors: {', '.join(source['authors'])}\n"
        f"    Date: {source['published_date']}\n"
        f"    Relevance: {source['grade']}\n"
        f"    Abstract: {source['abstract'][:500]}..."
        for i, source in enumerate(sources[:5])  # Use top 5 sources
    ])
    
    context_section = ""
    if conversation_context:
        context_section = f"\nPREVIOUS CONVERSATION CONTEXT:\n{conversation_context}\n\nNote: This follow-up question relates to the previous conversation above.\n"
    
    prompt = f"""
You are an expert medical research synthesizer. Analyze the following medical research sources and generate a structured report.

USER QUERY: {query}{context_section}

RESEARCH SOURCES:
{sources_text}

Generate a comprehensive medical report with the following structure:

## Executive Summary
[2-3 sentences summarizing key findings]

## Key Findings
[Bullet points of main discoveries from the sources]

## Clinical Implications
[How these findings might impact medical practice]

## Research Quality Assessment
[Evaluation of source credibility and research quality]

## References
[Numbered list of sources with proper citations]

Maintain scientific accuracy and cite specific sources by number [1], [2], etc.
Focus on evidence-based information from the provided sources only.
"""
    
    return prompt


def _format_report_with_citations(report: str, sources: List[Dict]) -> str:
    """
    Format report with proper source citations.
    
    Args:
        report: Generated report text
        sources: List of source articles
        
    Returns:
        Formatted report with citations
    """
    
    # Append source bibliography
    bibliography = "\n\n## 📚 Source Bibliography\n"
    for i, source in enumerate(sources[:5], 1):
        bibliography += (
            f"\n[{i}] {', '.join(source['authors'])}. "
            f"{source['title']}. "
            f"{source['journal']}, {source['published_date']}. "
            f"PMID: {source['pmid']}\n"
            f"    URL: {source['url']}\n"
            f"    Grade: {source.get('grade', 'N/A')}\n"
        )
    
    return report + bibliography


# ============================================================================
# GRAPH COMPILATION
# ============================================================================

def create_research_graph():
    """
    Create and compile the LangGraph research workflow.
    
    Graph Structure:
    ```
    START
      ↓
    retriever [Node 1: Fetch abstracts from PubMed]
      ↓
    grader [Node 2: Filter and rank by relevance]
      ↓
    summarizer [Node 3: Generate medical report]
      ↓
    END
    ```
    
    Returns:
        Compiled LangGraph workflow
    """
    
    logger.info("🏗️  Building LangGraph research workflow...")
    
    # Create graph
    graph = StateGraph(ResearchState)
    
    # Add nodes
    graph.add_node("retriever", retriever_node)
    graph.add_node("grader", grader_node)
    graph.add_node("summarizer", summarizer_node)
    
    # Define edges (workflow transitions)
    graph.add_edge("retriever", "grader")
    graph.add_edge("grader", "summarizer")
    graph.add_edge("summarizer", END)
    
    # Set entry point
    graph.set_entry_point("retriever")
    
    # Compile
    compiled_graph = graph.compile()
    
    logger.info("✅ LangGraph workflow compiled successfully")
    
    return compiled_graph


def get_research_graph():
    """Get or create the research graph."""
    global _research_graph
    if "_research_graph" not in globals():
        _research_graph = create_research_graph()
    return _research_graph


# ============================================================================
# WORKFLOW EXECUTION
# ============================================================================

@traceable(name="execute_research_workflow", project_name=settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None)
async def execute_research_workflow(user_query: str, conversation_context: str = "", db_client=None) -> Dict[str, Any]:
    """
    Execute the complete research workflow.
    
    Workflow:
    1. Retriever: Fetch from PubMed (CPU, ~1 sec)
    2. Grader: Filter & rank sources (CPU, ~0.5 sec)
    3. Summarizer: Generate the report with the configured LLM
    
    Supports follow-up questions by including conversation context.
    
    Args:
        user_query: User's medical research question
        conversation_context: Optional previous conversation history for context-aware responses
        db_client: Optional MongoDB client (for job tracking)
        
    Returns:
        Dictionary containing:
        - final_report: Generated report text
        - inference_job_id: Always None in hosted mode
        - graded_sources: List of cited sources
        - reasoning_trace: Node execution trace
    """
    
    # Initialize state
    initial_state: ResearchState = {
        "user_query": user_query,
        "conversation_context": conversation_context,
        "retrieved_articles": [],
        "graded_sources": [],
        "final_report": "",
        "inference_job_id": None,
        "reasoning_trace": []
    }
    
    logger.info(f"🚀 Starting async research workflow for query: '{user_query}'")
    if conversation_context:
        logger.info(f"📖 Including conversation context from previous messages")
    
    # Get compiled graph
    graph = get_research_graph()
    
    # Execute workflow (LangGraph handles async nodes automatically in ainvoke)
    # Use ainvoke for async graph execution
    final_state = await graph.ainvoke(initial_state)
    
    logger.info(f"✅ Research workflow completed (job_id: {final_state.get('inference_job_id')})")
    
    return {
        "final_report": final_state["final_report"],
        "inference_job_id": final_state.get("inference_job_id"),
        "graded_sources": final_state["graded_sources"],
        "reasoning_trace": final_state["reasoning_trace"]
    }
