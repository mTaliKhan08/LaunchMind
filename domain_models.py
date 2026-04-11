"""
Domain Research Data Models

This module defines the data structures used for domain identification, research, and insights.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime


class DomainAnalysis(BaseModel):
    """Result of domain identification from startup idea"""
    category: str = Field(..., description="Domain category (e.g., SaaS, Marketplace, B2C, etc.)")
    primary_market: str = Field(..., description="Primary target market")
    secondary_markets: List[str] = Field(default_factory=list, description="Secondary markets")
    description: str = Field(..., description="Short description of domain characteristics")
    confidence: float = Field(default=0.85, description="Confidence score (0-1)")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self):
        return self.model_dump()


class Competitor(BaseModel):
    """Competitor information"""
    name: str
    description: str
    market_position: str
    key_features: List[str] = Field(default_factory=list)
    target_market: str = ""
    website: Optional[str] = None


class TechStackRecommendation(BaseModel):
    """Technology stack recommendation"""
    backend: Optional[str] = None
    frontend: Optional[str] = None
    database: Optional[str] = None
    infrastructure: Optional[str] = None
    key_libraries: List[str] = Field(default_factory=list)
    reasoning: str = ""


class MarketSizing(BaseModel):
    """Market sizing estimation"""
    tam_estimate: Optional[str] = None  # Total Addressable Market
    growth_rate: Optional[str] = None
    market_trends: List[str] = Field(default_factory=list)
    opportunity_size: str = ""


class DomainResearch(BaseModel):
    """Consolidated domain research findings"""
    competitors: List[Competitor] = Field(default_factory=list)
    tech_stack: TechStackRecommendation = Field(default_factory=TechStackRecommendation)
    market_sizing: MarketSizing = Field(default_factory=MarketSizing)
    github_trends: Dict[str, Any] = Field(default_factory=dict)
    industry_news: List[Dict[str, str]] = Field(default_factory=list)
    research_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self):
        return self.model_dump()


class DomainInsights(BaseModel):
    """Synthesized domain insights"""
    key_competitors: List[str] = Field(default_factory=list)
    positioning_opportunity: str = ""
    recommended_tech: List[str] = Field(default_factory=list)
    market_size_estimate: str = ""
    domain_risks: List[str] = Field(default_factory=list)
    domain_opportunities: List[str] = Field(default_factory=list)
    competitive_advantage: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self):
        return self.model_dump()


class DomainAngleEvaluation(BaseModel):
    """Evaluation of a domain angle (for Tree-of-Thoughts)"""
    angle_name: str
    description: str
    feasibility: int = Field(..., ge=1, le=10)
    desirability: int = Field(..., ge=1, le=10)
    viability: int = Field(..., ge=1, le=10)
    reasoning: str
    selected: bool = False

    def total_score(self) -> float:
        return (self.feasibility + self.desirability + self.viability) / 3


class DomainPrompts(BaseModel):
    """Domain-specific system prompts for each agent"""
    product_prompt: str = ""
    engineer_prompt: str = ""
    marketing_prompt: str = ""
    qa_prompt: str = ""
    domain_context: str = ""  # General domain context for all agents

    def to_dict(self):
        return self.model_dump()


class DomainContext(BaseModel):
    """Complete domain context to pass to other agents"""
    domain_analysis: DomainAnalysis
    domain_research: DomainResearch
    domain_insights: DomainInsights
    domain_prompts: DomainPrompts
    selected_angle: Optional[str] = None

    def to_dict(self):
        return self.model_dump()
