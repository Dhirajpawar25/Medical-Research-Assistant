"""
Test suite for the LangGraph research workflow.
Demonstrates testing patterns for Agentic RAG.
"""

import pytest
import json
from typing import List, Dict, Any
from unittest.mock import Mock, patch, AsyncMock

from app.agents.graph import (
    create_research_graph,
    execute_research_workflow,
    _calculate_relevance_score,
    _assign_grade
)
from app.tools.pubmed_retriever import PubMedArticle, PubMedRetriever
from app.core.config import Settings


class TestRelevanceScoring:
    """Test the relevance scoring algorithm."""
    
    def test_perfect_match(self):
        """Article with all query terms should score high."""
        query = "diabetes treatment"
        article = {
            "title": "Efficacy of Insulin and GLP-1 Agonists for Diabetes Treatment",
            "abstract": "This study examines the effectiveness of diabetes treatment modalities...",
            "mesh_terms": ["Diabetes Mellitus", "Treatment"]
        }
        
        score = _calculate_relevance_score(query, article)
        assert score >= 0.8, f"Score should be high: {score}"
    
    def test_no_match(self):
        """Article with no query terms should score low."""
        query = "diabetes treatment"
        article = {
            "title": "Cardiovascular Changes in Healthy Adults",
            "abstract": "This study examines heart disease in asymptomatic populations...",
            "mesh_terms": ["Cardiovascular Diseases", "Adult"]
        }
        
        score = _calculate_relevance_score(query, article)
        assert score < 0.5, f"Score should be low: {score}"
    
    def test_partial_match(self):
        """Article with some query terms should score medium."""
        query = "diabetes treatment"
        article = {
            "title": "Managing Diabetes in Clinical Practice",
            "abstract": "Guidelines for cardiovascular management...",
            "mesh_terms": ["Diabetes Mellitus"]
        }
        
        score = _calculate_relevance_score(query, article)
        assert 0.4 <= score <= 0.8, f"Score should be medium: {score}"


class TestGradeAssignment:
    """Test grade assignment based on relevance score."""
    
    def test_grade_a(self):
        """Score >= 0.8 should be Grade A."""
        grade = _assign_grade(0.85)
        assert "A" in grade
    
    def test_grade_b(self):
        """Score 0.6-0.8 should be Grade B."""
        grade = _assign_grade(0.70)
        assert "B" in grade
    
    def test_grade_c(self):
        """Score < 0.6 should be Grade C."""
        grade = _assign_grade(0.50)
        assert "C" in grade


class TestPubMedRetriever:
    """Test PubMed retrieval functionality."""
    
    @patch('app.tools.pubmed_retriever.Entrez.esearch')
    def test_search_returns_pmids(self, mock_search):
        """Search should return list of PMIDs."""
        mock_search.return_value.read.return_value = json.dumps({
            "esearchresult": {
                "idlist": ["12345678", "87654321", "11111111"]
            }
        }).encode('utf-8')
        
        retriever = PubMedRetriever()
        pmids = retriever.search("diabetes treatment", max_results=3)
        
        assert len(pmids) == 3
        assert "12345678" in pmids
    
    @patch('app.tools.pubmed_retriever.Entrez.esearch')
    def test_search_empty_results(self, mock_search):
        """Search with no results should return empty list."""
        mock_search.return_value.read.return_value = json.dumps({
            "esearchresult": {"idlist": []}
        }).encode('utf-8')
        
        retriever = PubMedRetriever()
        pmids = retriever.search("nonexistent_disease_xyz_123")
        
        assert pmids == []


class TestPubMedArticleModel:
    """Test PubMedArticle data model."""
    
    def test_article_creation(self):
        """Article should be created with all fields."""
        article = PubMedArticle(
            pmid="12345678",
            title="Test Article",
            abstract="Abstract content",
            authors=["Smith", "Johnson"],
            published_date="2024-01-15",
            journal="The Lancet",
            mesh_terms=["Diabetes", "Treatment"]
        )
        
        assert article.pmid == "12345678"
        assert article.title == "Test Article"
        assert len(article.authors) == 2
    
    def test_article_to_dict(self):
        """Article should convert to dictionary."""
        article = PubMedArticle(
            pmid="12345678",
            title="Test Article",
            abstract="Abstract content",
            authors=["Smith", "Johnson"],
            published_date="2024-01-15",
            journal="The Lancet",
            mesh_terms=["Diabetes", "Treatment"]
        )
        
        article_dict = article.to_dict()
        assert article_dict["pmid"] == "12345678"
        assert isinstance(article_dict, dict)
        assert "url" in article_dict


class TestLangGraphWorkflow:
    """Test the LangGraph workflow."""
    
    def test_graph_compilation(self):
        """Graph should compile without errors."""
        graph = create_research_graph()
        assert graph is not None
    
    @pytest.mark.asyncio
    @patch('app.tools.pubmed_retriever.PubMedRetriever.retrieve')
    @patch('app.agents.graph.OllamaLLM')
    async def test_workflow_execution(self, mock_llm, mock_retrieve):
        """Full workflow should execute successfully."""
        # Mock PubMed retrieval
        mock_article = PubMedArticle(
            pmid="12345678",
            title="Test Article",
            abstract="Test abstract",
            authors=["Test Author"],
            published_date="2024-01-15",
            journal="Test Journal",
            mesh_terms=["Diabetes"]
        )
        mock_retrieve.return_value = [mock_article]
        
        # Mock Ollama LLM
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.return_value = "## Executive Summary\nTest report"
        mock_llm.return_value = mock_llm_instance
        
        # Execute workflow
        result = await execute_research_workflow("diabetes treatment")
        
        # Verify results
        assert "final_report" in result
        assert "graded_sources" in result
        assert "reasoning_trace" in result
        assert len(result["reasoning_trace"]) > 0


class TestResearchState:
    """Test state management."""
    
    def test_state_initialization(self):
        """State should initialize with required fields."""
        from app.agents.graph import ResearchState
        
        state: ResearchState = {
            "user_query": "diabetes treatment",
            "retrieved_articles": [],
            "graded_sources": [],
            "final_report": "",
            "reasoning_trace": []
        }
        
        assert state["user_query"] == "diabetes treatment"
        assert isinstance(state["retrieved_articles"], list)
        assert isinstance(state["reasoning_trace"], list)


class TestIntegration:
    """Integration tests for the full system."""
    
    @pytest.mark.asyncio
    async def test_api_health_endpoint(self):
        """Health endpoint should return status."""
        from main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    @pytest.mark.asyncio
    async def test_config_endpoint(self):
        """Config endpoint should return configuration."""
        from main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        response = client.get("/config")
        
        assert response.status_code == 200
        config = response.json()
        assert "ollama_model" in config
        assert "langsmith_enabled" in config


# ============================================================================
# PYTEST FIXTURES
# ============================================================================

@pytest.fixture
def sample_article():
    """Provide a sample PubMed article."""
    return PubMedArticle(
        pmid="12345678",
        title="Efficacy of SGLT2 Inhibitors in Type 2 Diabetes Treatment",
        abstract="This randomized controlled trial examines the efficacy...",
        authors=["Smith", "Johnson", "Lee"],
        published_date="2024-01-15",
        journal="The Lancet",
        mesh_terms=["Diabetes Mellitus, Type 2", "Hypoglycemic Agents"]
    )


@pytest.fixture
def sample_query():
    """Provide a sample research query."""
    return "What are the latest treatments for type 2 diabetes?"


# ============================================================================
# TEST EXECUTION
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
