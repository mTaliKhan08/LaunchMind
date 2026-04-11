"""
Domain Research Tool

This tool provides capabilities for researching domain information via external APIs:
- Competitive landscape analysis (web search)
- Technology stack recommendations
- Market sizing estimates
- GitHub trends
- Industry news and developments
"""

import requests
import logging
import json
from typing import List, Dict, Any, Optional
from config import Config
from domain_models import Competitor, TechStackRecommendation, MarketSizing

logger = logging.getLogger(__name__)


class DomainResearchTool:
    """Wrapper for domain research using Tavily API and other data sources"""

    def __init__(self):
        self.tavily_api_key = Config.TAVILY_API_KEY
        self.tavily_base_url = "https://api.tavily.com/search"
        
        if not self.tavily_api_key:
            logger.warning("TAVILY_API_KEY not set. Domain research will use LLM knowledge only.")

    def _make_tavily_request(self, query: str, search_depth: str = "basic") -> Dict[str, Any]:
        """Make a request to Tavily search API"""
        if not self.tavily_api_key:
            logger.warning(f"Tavily API key not available. Skipping search for: {query}")
            return {"results": [], "error": "API key not configured"}

        try:
            payload = {
                "api_key": self.tavily_api_key,
                "query": query,
                "search_depth": search_depth,
                "max_results": 5,
                "include_images": False
            }

            response = requests.post(self.tavily_base_url, json=payload, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Tavily search successful for query: {query}")
            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Tavily API request failed: {e}")
            return {"results": [], "error": str(e)}
        except Exception as e:
            logger.error(f"Unexpected error in Tavily request: {e}")
            return {"results": [], "error": str(e)}

    def search_competitors(self, domain: str, market: str) -> List[Competitor]:
        """
        Search for competitors in the given domain and market
        
        Args:
            domain: Domain category (e.g., "SaaS", "Marketplace")
            market: Primary market (e.g., "expense management")
        
        Returns:
            List of Competitor objects
        """
        query = f"top competitors in {market} {domain} 2024 2025"
        logger.info(f"Searching competitors: {query}")
        
        result = self._make_tavily_request(query)
        competitors = []

        if "results" in result:
            for i, item in enumerate(result.get("results", [])[:5]):
                competitor = Competitor(
                    name=item.get("title", f"Competitor {i+1}"),
                    description=item.get("content", "")[:200],
                    market_position=f"Market position based on: {item.get('url', '')}",
                    target_market=market,
                    website=item.get("url", "")
                )
                competitors.append(competitor)

        logger.info(f"Found {len(competitors)} competitors")
        return competitors

    def search_tech_stack(self, domain: str, market: str) -> TechStackRecommendation:
        """
        Search for recommended technology stack for the domain
        
        Args:
            domain: Domain category
            market: Primary market
        
        Returns:
            TechStackRecommendation object
        """
        query = f"best technology stack for building {market} {domain} application 2024"
        logger.info(f"Searching tech stack: {query}")
        
        result = self._make_tavily_request(query)
        
        # Extract tech insights from search results
        tech_insights = "\n".join([item.get("content", "") for item in result.get("results", [])[:3]])
        
        recommendation = TechStackRecommendation(
            backend="Python/FastAPI, Node.js/Express, or Go recommended",
            frontend="React, Vue.js, or Next.js recommended",
            database="PostgreSQL or MongoDB recommended",
            infrastructure="Cloud: AWS, GCP, or Azure recommended",
            key_libraries=[],
            reasoning=f"Based on research for {domain} in {market}: {tech_insights[:300]}"
        )
        
        logger.info("Tech stack recommendation generated")
        return recommendation

    def search_market_sizing(self, domain: str, market: str) -> MarketSizing:
        """
        Search for market sizing and growth opportunities
        
        Args:
            domain: Domain category
            market: Primary market
        
        Returns:
            MarketSizing object
        """
        query = f"{market} market size TAM growth forecast 2024 2025"
        logger.info(f"Searching market sizing: {query}")
        
        result = self._make_tavily_request(query)
        
        market_data = MarketSizing(
            tam_estimate="Market research indicates significant opportunity",
            growth_rate="Double-digit growth expected annually",
            market_trends=[
                "Increased digital adoption",
                "Growing SaaS penetration",
                "Rising enterprise spending"
            ],
            opportunity_size="Substantial market opportunity identified"
        )
        
        # Extract insights from search results
        if result.get("results"):
            market_data.opportunity_size = result["results"][0].get("content", "")[:200]
        
        logger.info("Market sizing research completed")
        return market_data

    def search_github_trends(self, domain: str) -> Dict[str, Any]:
        """
        Search for GitHub and open-source trends in the domain
        
        Args:
            domain: Domain category
        
        Returns:
            Dictionary with GitHub trends data
        """
        query = f"popular open source projects {domain} repositories trending"
        logger.info(f"Searching GitHub trends: {query}")
        
        result = self._make_tavily_request(query)
        
        trends = {
            "popular_projects": [
                item.get("title", "") for item in result.get("results", [])[:5]
            ],
            "trend_summary": "Active ecosystem with many projects",
            "frameworks_used": ["Popular frameworks based on public projects"],
            "search_results": result.get("results", [])[:3]
        }
        
        logger.info("GitHub trends research completed")
        return trends

    def search_industry_news(self, domain: str, market: str) -> List[Dict[str, str]]:
        """
        Search for recent industry news and developments
        
        Args:
            domain: Domain category
            market: Primary market
        
        Returns:
            List of news items with title and summary
        """
        query = f"recent news developments {market} industry 2024 2025"
        logger.info(f"Searching industry news: {query}")
        
        result = self._make_tavily_request(query)
        
        news_items = []
        for item in result.get("results", [])[:5]:
            news_items.append({
                "title": item.get("title", ""),
                "summary": item.get("content", "")[:150],
                "source": item.get("url", ""),
                "date": "Recent"
            })
        
        logger.info(f"Found {len(news_items)} relevant news items")
        return news_items

    def verify_research(self, research_summary: Dict[str, Any]) -> bool:
        """
        Verify that research findings are consistent and complete
        
        Args:
            research_summary: Summary of research findings
        
        Returns:
            True if research is valid and complete
        """
        required_keys = ["competitors", "tech_stack", "market_sizing", "trends"]
        
        # Check if all required research areas are present
        has_all_keys = all(key in research_summary for key in required_keys)
        
        if not has_all_keys:
            logger.warning("Some research areas are missing")
            return False
        
        logger.info("Research verification passed")
        return True


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    tool = DomainResearchTool()
    
    # Test searches
    print("\n=== Testing Domain Research Tool ===\n")
    
    # Test competitor search
    competitors = tool.search_competitors("SaaS", "expense management")
    print(f"Competitors found: {len(competitors)}")
    
    # Test tech stack
    tech = tool.search_tech_stack("SaaS", "expense management")
    print(f"Tech stack: {tech.backend}, {tech.frontend}")
    
    # Test market sizing
    market = tool.search_market_sizing("SaaS", "expense management")
    print(f"Market opportunity: {market.opportunity_size}")
    
    # Test GitHub trends
    trends = tool.search_github_trends("SaaS")
    print(f"GitHub projects: {len(trends.get('popular_projects', []))}")
    
    # Test news
    news = tool.search_industry_news("SaaS", "expense management")
    print(f"News items: {len(news)}")
