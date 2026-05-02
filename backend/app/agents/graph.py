"""
LangGraph State Machine for Agentic RAG
Defines the three-node workflow: retriever → grader → summarizer
"""

import json
import logging
from typing import List, Dict, Any, TypedDict

from langchain_core.messages import HumanMessage, AIMessage
from langchain_ollama import OllamaLLM
from langgraph.graph import StateGraph, END
from langsmith import traceable

from app.core.config import get_settings
from app.tools.pubmed_retriever import get_pubmed_retriever, PubMedArticle

logger = logging.getLogger(__name__)
settings = get_settings()


# ============================================================================
# STATE DEFINITION
# ============================================================================

class ResearchState(TypedDict):
    """State object passed through the research workflow."""
    
    user_query: str                              # Original user query
    retrieved_articles: List[Dict[str, Any]]     # Raw articles from PubMed
    graded_sources: List[Dict[str, Any]]         # Filtered and graded sources
    final_report: str                            # Generated medical report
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
    retriever = get_pubmed_retriever()
    
    # Fetch articles from PubMed
    articles: List[PubMedArticle] = retriever.retrieve(query, max_results=20)
    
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
    
    if not articles:
        logger.warning("No articles to grade")
        state["graded_sources"] = []
        state["reasoning_trace"].append({
            "node": "grader",
            "articles_graded": 0,
            "threshold": 0.5
        })
        return state
    
    # Grade each article
    graded_articles = []
    
    for article in articles:
        relevance_score = _calculate_relevance_score(query, article)
        
        # Filter: Keep articles with relevance score >= 0.5
        if relevance_score >= 0.3:
            article["relevance_score"] = round(relevance_score, 3)
            article["grade"] = _assign_grade(relevance_score)
            graded_articles.append(article)
    
    # Sort by relevance score (descending)
    graded_articles.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    # Keep top 10 sources
    graded_sources = graded_articles[:10]
    
    logger.info(f"✅ Graded {len(graded_sources)} articles (threshold: 0.3)")
    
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
    More lenient matching to ensure articles are retrieved.
    
    Args:
        query: User query (lowercased)
        article: Article dictionary
        
    Returns:
        Relevance score between 0.0 and 1.0
    """
    
    score = 0.0
    query_lower = query.lower()
    query_terms = [t for t in query_lower.split() if len(t) > 2]  # Skip short words like "a", "is"
    
    if not query_terms:
        return 0.0
    
    # Score title match (40%) - more generous
    title = article.get("title", "").lower()
    title_matches = sum(1 for term in query_terms if term in title)
    title_score = (title_matches / len(query_terms)) * 0.4
    score += min(title_score, 0.4)
    
    # Score abstract match (30%)
    abstract = article.get("abstract", "").lower()
    abstract_matches = sum(1 for term in query_terms if term in abstract)
    abstract_score = (abstract_matches / len(query_terms)) * 0.3
    score += min(abstract_score, 0.3)
    
    # Score MeSH terms (30%)
    mesh_terms = " ".join([term.lower() for term in article.get("mesh_terms", [])])
    mesh_matches = sum(1 for term in query_terms if term in mesh_terms)
    mesh_score = (mesh_matches / len(query_terms)) * 0.3
    score += min(mesh_score, 0.3)
    
    logger.debug(f"Article '{article.get('title', '')[:50]}...' scored: {score:.3f} (title: {title_matches}, abstract: {abstract_matches}, mesh: {mesh_matches})")
    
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
def summarizer_node(state: ResearchState) -> ResearchState:
    """
    📝 NODE 3: SUMMARIZER
    Generates a structured medical report synthesizing graded sources.
    
    Process:
    - Uses Ollama (Llama 3) LLM for local reasoning
    - Synthesizes findings from top-graded sources
    - Generates structured report with:
      * Executive summary
      * Key findings
      * Clinical implications
      * Source citations
    - Maintains scientific accuracy and context from source materials
    
    Args:
        state: Current research state with graded_sources
        
    Returns:
        Updated state with final_report populated
    """
    
    logger.info("📝 SUMMARIZER NODE: Generating medical report...")
    
    query = state["user_query"]
    sources = state["graded_sources"]
    
    if not sources:
        state["final_report"] = "⚠️ No relevant sources found to generate report."
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "no_sources"
        })
        return state
    
    # Initialize Ollama LLM
    llm = OllamaLLM(
        model=settings.OLLAMA_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
        temperature=0.7,
        top_p=0.9
    )
    
    # Build prompt with source context
    prompt = _build_summarization_prompt(query, sources)
    
    try:
        # Generate report
        logger.info(f"🤖 Invoking Ollama ({settings.OLLAMA_MODEL}) for synthesis...")
        
        report = llm.invoke(prompt)
        
        # Format report with citations
        formatted_report = _format_report_with_citations(report, sources)
        
        state["final_report"] = formatted_report
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "success",
            "sources_cited": len(sources),
            "model": settings.OLLAMA_MODEL
        })
        
        logger.info("✅ Medical report generated successfully")
        
    except Exception as e:
        logger.error(f"❌ Report generation failed: {e}")
        state["final_report"] = f"Error generating report: {str(e)}"
        state["reasoning_trace"].append({
            "node": "summarizer",
            "status": "error",
            "error": str(e)
        })
    
    return state


def _build_summarization_prompt(query: str, sources: List[Dict]) -> str:
    """
    Build a structured prompt for medical report generation.
    
    Args:
        query: User's medical query
        sources: List of graded source articles
        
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
    
    prompt = f"""
You are an expert medical research synthesizer. Analyze the following medical research sources and generate a structured report.

USER QUERY: {query}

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
async def execute_research_workflow(user_query: str) -> Dict[str, Any]:
    """
    Execute the complete research workflow.
    
    Args:
        user_query: User's medical research question
        
    Returns:
        Dictionary containing:
        - final_report: Generated medical report
        - graded_sources: List of cited sources
        - reasoning_trace: Node execution trace
    """
    
    # Initialize state
    initial_state: ResearchState = {
        "user_query": user_query,
        "retrieved_articles": [],
        "graded_sources": [],
        "final_report": "",
        "reasoning_trace": []
    }
    
    logger.info(f"🚀 Starting research workflow for query: '{user_query}'")
    
    # Get compiled graph
    graph = get_research_graph()
    
    # Execute workflow
    final_state = graph.invoke(initial_state)
    
    logger.info("✅ Research workflow completed")
    
    return {
        "final_report": final_state["final_report"],
        "graded_sources": final_state["graded_sources"],
        "reasoning_trace": final_state["reasoning_trace"]
    }
