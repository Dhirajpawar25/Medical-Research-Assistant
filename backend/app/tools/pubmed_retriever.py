"""
PubMed Retriever Tool
Fetches medical abstracts from PubMed using NCBI's Bio.Entrez API.
"""

import logging
import time
from typing import List, Dict, Optional
from datetime import datetime
import json
import xml.etree.ElementTree as ET

import requests
from Bio import Entrez

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Configure Entrez email (required by NCBI)
Entrez.email = settings.NCBI_EMAIL
if settings.NCBI_API_KEY:
    Entrez.api_key = settings.NCBI_API_KEY


class PubMedArticle:
    """Data model for a PubMed article."""
    
    def __init__(
        self,
        pmid: str,
        title: str,
        abstract: str,
        authors: List[str],
        published_date: str,
        journal: str,
        mesh_terms: List[str],
        relevance_score: float = 1.0
    ):
        self.pmid = pmid
        self.title = title
        self.abstract = abstract
        self.authors = authors
        self.published_date = published_date
        self.journal = journal
        self.mesh_terms = mesh_terms
        self.relevance_score = relevance_score
        self.url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    
    def to_dict(self) -> Dict:
        """Convert article to dictionary."""
        return {
            "pmid": self.pmid,
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors[:3],  # First 3 authors
            "published_date": self.published_date,
            "journal": self.journal,
            "mesh_terms": self.mesh_terms[:5],  # Top 5 MeSH terms
            "relevance_score": round(self.relevance_score, 3),
            "url": self.url,
            "source": "PubMed"
        }


class PubMedRetriever:
    """Retriever for fetching and processing PubMed articles."""
    
    def __init__(self, max_results: int = 20, retries: int = 3):
        """
        Initialize PubMed Retriever.
        
        Args:
            max_results: Maximum number of articles to fetch
            retries: Number of retry attempts for API calls
        """
        self.max_results = max_results
        self.retries = retries
    
    def search(self, query: str, max_results: Optional[int] = None) -> List[str]:
        """
        Search PubMed for articles matching the query.
        
        Args:
            query: Medical research query (e.g., "diabetes treatment")
            max_results: Override default max results
            
        Returns:
            List of PubMed IDs (PMIDs)
        """
        results = max_results or self.max_results
        
        logger.info(f"🔍 Searching PubMed for: '{query}'")
        logger.info(f"📧 Using email: {Entrez.email}")
        logger.info(f"🔑 API key configured: {bool(Entrez.api_key)}")
        
        try:
            # Search with retry logic
            for attempt in range(self.retries):
                try:
                    logger.info(f"Attempt {attempt + 1}/{self.retries} - Calling Entrez.esearch...")
                    
                    handle = Entrez.esearch(
                        db="pubmed",
                        term=query,
                        retmax=results,
                        sort="relevance"  # Sort by relevance
                    )
                    
                    raw_response = handle.read()
                    handle.close()

                    if isinstance(raw_response, bytes):
                        raw_response = raw_response.decode("utf-8", errors="ignore")

                    pmids = self._parse_search_response(raw_response)
                    logger.info(f"NCBI response parsed, found {len(pmids)} IDs")
                    logger.info(f"✅ Found {len(pmids)} articles")
                    return pmids
                    
                except Exception as e:
                    if attempt < self.retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.warning(f"Retry {attempt + 1}/{self.retries} after {wait_time}s. Error: {str(e)}")
                        time.sleep(wait_time)
                    else:
                        raise
        
        except Exception as e:
            logger.error(f"❌ PubMed search failed after {self.retries} attempts: {str(e)}", exc_info=True)
            return []

    def _parse_search_response(self, raw_response: str) -> List[str]:
        """Parse PubMed search results from JSON or XML payloads."""
        if not raw_response:
            return []

        payload = raw_response.strip()

        try:
            if payload.startswith("{"):
                data = json.loads(payload)
                return data.get("esearchresult", {}).get("idlist", []) or data.get("IdList", [])
        except Exception:
            pass

        try:
            root = ET.fromstring(payload)
            id_list = []
            for id_element in root.findall(".//Id"):
                if id_element.text:
                    id_list.append(id_element.text.strip())
            return id_list
        except Exception:
            logger.warning("⚠️  Could not parse PubMed search response")
            return []
    
    def fetch_details(self, pmids: List[str]) -> List[PubMedArticle]:
        """
        Fetch detailed information for articles.
        
        Args:
            pmids: List of PubMed IDs
            
        Returns:
            List of PubMedArticle objects
        """
        articles = []
        
        if not pmids:
            return articles
        
        try:
            # Fetch in batches (NCBI limits)
            batch_size = 10
            for i in range(0, len(pmids), batch_size):
                batch = pmids[i:i + batch_size]
                
                logger.info(f"📥 Fetching details for {len(batch)} articles...")
                
                handle = Entrez.efetch(
                    db="pubmed",
                    id=",".join(batch),
                    rettype="xml",
                    retmode="xml"
                )
                records = Entrez.read(handle)
                handle.close()
                
                # Parse XML records
                for record in records["PubmedArticle"]:
                    try:
                        article = self._parse_article(record)
                        if article and article.abstract:  # Only keep articles with abstracts
                            articles.append(article)
                    except Exception as e:
                        logger.warning(f"Failed to parse article: {e}")
                        continue
                
                # Respect NCBI rate limits
                time.sleep(0.5)
        
        except Exception as e:
            logger.error(f"❌ Failed to fetch article details: {e}")
        
        return articles
    
    def _parse_article(self, record: Dict) -> Optional[PubMedArticle]:
        """
        Parse a single PubMed article record.
        
        Args:
            record: XML record from PubMed
            
        Returns:
            PubMedArticle object or None if parsing fails
        """
        try:
            medline_citation = record.get("MedlineCitation", {})
            article = medline_citation.get("Article", {})
            
            # Extract PMID
            pmid = medline_citation.get("PMID", "")
            
            # Extract title
            title = article.get("ArticleTitle", "No Title")
            
            # Extract abstract
            abstract_obj = article.get("Abstract", {})
            if isinstance(abstract_obj, dict):
                abstract_list = abstract_obj.get("AbstractText", [])
                if isinstance(abstract_list, list):
                    abstract = " ".join([str(t) for t in abstract_list])
                else:
                    abstract = str(abstract_list) if abstract_list else ""
            else:
                abstract = str(abstract_obj) if abstract_obj else ""
            
            # Extract authors
            authors = []
            author_list = article.get("AuthorList", [])
            if isinstance(author_list, list):
                for author in author_list[:5]:
                    last_name = author.get("LastName", "")
                    if last_name:
                        authors.append(last_name)
            
            # Extract publication date
            pub_date = article.get("ArticleDate", [{}])[0] if article.get("ArticleDate") else {}
            year = pub_date.get("Year", "")
            month = pub_date.get("Month", "01")
            day = pub_date.get("Day", "01")
            published_date = f"{year}-{month:0>2}-{day:0>2}" if year else str(datetime.now().date())
            
            # Extract journal
            journal = article.get("Journal", {}).get("Title", "Unknown Journal")
            
            # Extract MeSH terms
            mesh_terms = []
            mesh_heading_list = medline_citation.get("MeshHeadingList", [])
            if isinstance(mesh_heading_list, list):
                for mesh in mesh_heading_list[:10]:
                    descriptor = mesh.get("DescriptorName", "")
                    if descriptor:
                        mesh_terms.append(descriptor)
            
            return PubMedArticle(
                pmid=pmid,
                title=title,
                abstract=abstract,
                authors=authors,
                published_date=published_date,
                journal=journal,
                mesh_terms=mesh_terms
            )
        
        except Exception as e:
            logger.warning(f"Failed to parse article record: {e}")
            return None
    
    def retrieve(self, query: str, max_results: Optional[int] = None) -> List[PubMedArticle]:
        """
        Complete retrieval workflow: search → fetch → parse.
        
        Args:
            query: Medical research query
            max_results: Maximum articles to retrieve
            
        Returns:
            List of PubMedArticle objects
        """
        # Search for articles
        pmids = self.search(query, max_results)
        
        if not pmids:
            logger.info("No articles found in PubMed")
            return []
        
        # Fetch and parse article details
        articles = self.fetch_details(pmids)
        
        logger.info(f"📊 Retrieved {len(articles)} articles with abstracts")
        return articles


# Module-level retriever instance
_retriever = PubMedRetriever(max_results=20)


def get_pubmed_retriever() -> PubMedRetriever:
    """Get or create PubMed retriever instance."""
    return _retriever
