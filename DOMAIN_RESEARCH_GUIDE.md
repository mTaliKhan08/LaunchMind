# CEO Agent Domain Research Enhancement - Implementation Guide

## Overview

The CEO Agent has been enhanced with **comprehensive domain research capabilities** that enable it to identify business domains, research competitive landscapes, and generate domain-specific insights and prompts for downstream agents.

### Key Features

✅ **Domain Classification** - LLM-based identification of startup domain (SaaS, Marketplace, etc.)
✅ **Tree-of-Thoughts Reasoning** - Strategic evaluation of multiple domain angles
✅ **External Research (ReAct)** - Systematic research using Tavily API for:
   - Competitive landscape analysis
   - Technology stack recommendations
   - Market sizing estimates
   - GitHub trends  
   - Industry news
✅ **Domain Insights Generation** - Synthesis of research into actionable insights
✅ **Domain-Specific Prompts** - Tailored system prompts for Product, Engineer, Marketing, and QA agents

---

## Architecture

### New Files Created

1. **`domain_models.py`** - Data structures for domain research
   - `DomainAnalysis` - Domain classification results
   - `DomainResearch` - Consolidated external research findings
   - `DomainInsights` - Synthesized insights
   - `DomainPrompts` - Agent-specific system prompts
   - `DomainContext` - Complete domain context container

2. **`tools/domain_research_tool.py`** - Tavily API wrapper
   - `DomainResearchTool` class with methods:
     - `search_competitors()` - Find competitors in domain/market
     - `search_tech_stack()` - Find recommended technologies
     - `search_market_sizing()` - Find market growth indicators
     - `search_github_trends()` - Find trending projects
     - `search_industry_news()` - Find recent news
     - `verify_research()` - Cross-check research consistency

### Modified Files

1. **`config.py`**
   - Added `TAVILY_API_KEY` configuration

2. **`llm_client.py`**
   - Enhanced `call_structured()` method for structured JSON output with validation

3. **`agents/ceo_agent.py`**
   - Added domain research methods
   - Refactored `start_project()` workflow to include domain research phase
   - Updated state management for domain data

4. **`state_manager.py`**
   - Added domain-specific storage methods:
     - `save_domain_analysis()`, `get_domain_analysis()`
     - `save_domain_research()`, `get_domain_research()`
     - `save_domain_insights()`, `get_domain_insights()`
     - `save_domain_prompts()`, `get_domain_prompts()`

---

## Workflow

### Enhanced Project Initialization

The new `start_project()` workflow:

```
1. Save project metadata
   ↓
2. PHASE 1: Domain Classification
   classify_domain() → DomainAnalysis
   ↓
3. PHASE 2: Domain Angle Research (Tree-of-Thoughts)
   research_domain_angles() → Selected angle + reasoning
   ↓
4. PHASE 3: External Domain Research (ReAct)
   research_domain() → DomainResearch
   ↓
5. PHASE 4: Generate Domain Insights
   generate_domain_insights() → DomainInsights
   ↓
6. PHASE 5: Create Domain-Specific Prompts
   create_domain_prompts() → DomainPrompts
   ↓
7. Task Product Agent with domain context
   send_message(to="product", payload={"domain_context": ...})
```

### Domain Classification

**Method**: `classify_domain(idea: str) -> DomainAnalysis`

Accepts a raw startup idea and uses LLM to classify into categories:
- SaaS, Marketplace, Consumer App (B2C), B2B Platform, Open Source
- Desktop Application, Mobile Application, Infrastructure
- FinTech, HealthTech, EdTech, etc.

**Output**: `DomainAnalysis` object with:
- `category` - Domain category (e.g., "SaaS")
- `primary_market` - Main target market
- `secondary_markets` - Additional markets
- `description` - Domain characteristics
- `confidence` - Confidence score (0-1)

### Domain Angle Research (Tree-of-Thoughts)

**Method**: `research_domain_angles(domain_analysis) -> str`

Generates 3 distinct strategic angles for the domain and evaluates each by:
- Feasibility (1-10)
- Desirability (1-10)
- Viability (1-10)

Selects the best angle and returns reasoning.

### External Domain Research (ReAct Pattern)

**Method**: `research_domain(domain_analysis) -> DomainResearch`

Executes systematic external research through Tavily API:

1. **Reason**: Plan what to research based on domain
2. **Act**: Execute parallel API calls for:
   - Top 5 competitors
   - Recommended tech stack
   - Market sizing estimates
   - GitHub trends
   - Recent industry news
3. **Verify**: Cross-check findings for consistency

**Output**: `DomainResearch` object containing all research data

### Domain Insights Generation

**Method**: `generate_domain_insights(domain_analysis, domain_research) -> DomainInsights`

Synthesizes research into actionable insights:
- Key competitors summary
- Positioning opportunity (differentiation angle)
- Recommended technologies
- Market size estimate
- Domain-specific risks
- Domain-specific opportunities
- Competitive advantage

### Domain-Specific Prompt Generation

**Method**: `create_domain_prompts(domain_analysis, domain_insights) -> DomainPrompts`

Generates tailored system prompts for each agent:
- **Product Agent** - Domain-specific product strategy guidance
- **Engineer Agent** - Technology choices and recommendations
- **Marketing Agent** - Market positioning and targeting guidance
- **QA Agent** - Domain-specific validation criteria

---

## Configuration

### Environment Variables

Add to `.env` file:

```bash
# Tavily API for domain research (get key from https://tavily.com)
TAVILY_API_KEY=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

# Existing variables (unchanged)
GEMINI_API_KEY=...
GROQ_API_KEY=...
OPENAI_API_KEY=...
REDIS_HOST=localhost
REDIS_PORT=6379
# ... other config
```

### Setup

1. **Install dependencies** (if not already installed):
```bash
pip install pydantic requests
```

2. **Get Tavily API Key**:
   - Visit https://tavily.com
   - Sign up (free tier available)
   - Generate API key
   - Add to `.env` file

3. **Redis Setup** (ensure Redis is running):
```bash
# On Windows with Redis installed
redis-server

# Or using WSL/Docker
docker run -d -p 6379:6379 redis:latest
```

---

## Usage

### Basic Usage

```python
from llm_client import LLMClient
from message_bus import MessageBus
from state_manager import StateManager
from agents.ceo_agent import CEOAgent
from tools.slack_tool import SlackTool

# Initialize
llm = LLMClient("gemini", "gemini-3-flash-preview")
message_bus = MessageBus()
state_manager = StateManager()
slack_tool = SlackTool()

# Create CEO agent
ceo = CEOAgent(llm, message_bus, state_manager, slack_tool)

# Start project (now with domain research)
ceo.start_project("AI-powered expense manager for freelancers")

# Domain research data is automatically:
# - Analyzed
# - Stored in state
# - Passed to downstream agents
```

### Advanced Usage - Individual Domain Research

```python
from agents.ceo_agent import CEOAgent

# Create CEO agent instance...
ceo = CEOAgent(...)

# Test domain classification
domain = ceo.classify_domain("Build a marketplace for contractors")
print(f"Domain: {domain.category}")
print(f"Market: {domain.primary_market}")

# Research domain angles
angles = ceo.research_domain_angles(domain)
print(f"Best angle: {angles}")

# Execute external research
research = ceo.research_domain(domain)
print(f"Found {len(research.competitors)} competitors")
print(f"Tech stack: {research.tech_stack.backend}")

# Generate insights
insights = ceo.generate_domain_insights(domain, research)
print(f"Opportunities: {insights.domain_opportunities}")

# Create prompts
prompts = ceo.create_domain_prompts(domain, insights)
print(f"Product prompt: {prompts.product_prompt}")
```

---

## Testing

### Run Test Suite

```bash
# Run comprehensive domain research tests
python test_domain_research.py

# Test with specific startup idea
python test_domain_research.py --startup-idea "SaaS for project management"
```

### Test Coverage

The test script validates:
1. ✅ Domain classification accuracy
2. ✅ Tree-of-Thoughts angle generation
3. ✅ External research API calls (mocked if Tavily API unavailable)
4. ✅ Insights synthesis
5. ✅ Domain prompt generation
6. ✅ State persistence to Redis
7. ✅ Full integration with start_project()

---

## Data Structures

### DomainAnalysis

```python
{
    "category": "SaaS",
    "primary_market": "expense management for freelancers",
    "secondary_markets": ["small business accounting", "contractor management"],
    "description": "Web-based software service for finance automation",
    "confidence": 0.92,
    "timestamp": "2026-04-11T12:34:56.789"
}
```

### DomainResearch

```python
{
    "competitors": [Competitor(...), ...],  # Top 5 competitors
    "tech_stack": {
        "backend": "Python/FastAPI",
        "frontend": "React",
        "database": "PostgreSQL",
        "infrastructure": "AWS"
    },
    "market_sizing": {
        "tam_estimate": "Market research indicates strong opportunity",
        "growth_rate": "Double-digit growth",
        "market_trends": [...],
        "opportunity_size": "..."
    },
    "github_trends": {...},
    "industry_news": [{...}, ...],
    "research_timestamp": "..."
}
```

### DomainInsights

```python
{
    "key_competitors": ["Expensify", "Wave", "Zoho Expense"],
    "positioning_opportunity": "Privacy-first, freelancer-focused alternative",
    "recommended_tech": ["React", "Python/FastAPI", "PostgreSQL"],
    "market_size_estimate": "Large and growing market",
    "domain_risks": ["Competitive market", "High CAC"],
    "domain_opportunities": ["Vertical expansion", "Enterprise editions"],
    "competitive_advantage": "Superior UX for freelancers"
}
```

### DomainPrompts

```python
{
    "domain_context": "Domain: SaaS, Market: expense management, Key competitors: Expensify...",
    "product_prompt": "Focus on freelancer-specific features like 1099 tracking...",
    "engineer_prompt": "Use React and FastAPI for rapid iteration...",
    "marketing_prompt": "Position as privacy-first alternative to Expensify...",
    "qa_prompt": "Test edge cases for freelancer workflows..."
}
```

---

## Fallback Behavior

### Tavily API Unavailable

If Tavily API is not configured or fails:
- Domain classification still works (LLM-based)
- External research uses LLM training knowledge instead
- Workflow continues with warnings logged
- Insights are generated from available data

### LLM Structured Output Fails

- Retry up to 3 times
- Fall back to partial results with error indicators
- Continue workflow with whatever data is available

---

## Performance Notes

### Typical Execution Times

- **Domain Classification**: ~2-3 seconds
- **Tree-of-Thoughts Research**: ~5-8 seconds  
- **External Research (ReAct)**: ~10-20 seconds (Tavily API calls)
- **Insights Generation**: ~2-3 seconds
- **Prompt Generation**: ~2-3 seconds

**Total**: ~25-40 seconds for full domain research phase

### Optimization Tips

1. **Cache results** - Domains repeat; store and reuse
2. **Parallel execution** - External research calls already parallelized
3. **LLM selection** - Use faster models (Groq) for faster feedback
4. **Redis batching** - Bulk save domain data in transactions

---

## Troubleshooting

### "TAVILY_API_KEY not configured"
- Add API key to `.env` file
- Restart the application

### "Failed to parse JSON from LLM"
- Check LLM provider is working
- Try different LLM model or provider
- Check that structured output validation is enabled

### "Redis connection refused"
- Start Redis server: `redis-server`
- Check REDIS_HOST and REDIS_PORT in config

### Domain research returns incomplete results
- Check internet connectivity (for API calls)
- Verify Tavily API rate limits not exceeded
- Review logs for specific API errors

---

## Future Enhancements

🔮 **Planned features**:

1. **Domain-specific guardrails** - Regulatory requirements per domain (e.g., FinTech KYC)
2. **Competitor tracking** - Monitor competitor changes over time
3. **Market trend predictions** - ML-based market projection
4. **Custom domain taxonomy** - Organization-specific domain categorization
5. **Domain similarity matching** - Find similar domains in knowledge base
6. **Research report generation** - Automated domain research PDFs
7. **Multi-language support** - Research in multiple markets/languages
8. **Integration marketplace** - Connect to more research APIs (Crunchbase, etc.)

---

## API Reference

### CEOAgent Methods

```python
# Domain Classification
classify_domain(idea: str) -> DomainAnalysis

# Tree-of-Thoughts Research
research_domain_angles(domain_analysis: DomainAnalysis) -> str

# External Research (ReAct)
research_domain(domain_analysis: DomainAnalysis) -> DomainResearch

# Insights Generation
generate_domain_insights(domain_analysis: DomainAnalysis, 
                        domain_research: DomainResearch) -> DomainInsights

# Prompt Generation
create_domain_prompts(domain_analysis: DomainAnalysis, 
                     domain_insights: DomainInsights) -> DomainPrompts

# State Management
_save_domain_state() -> None
```

### DomainResearchTool Methods

```python
search_competitors(domain: str, market: str) -> List[Competitor]
search_tech_stack(domain: str, market: str) -> TechStackRecommendation
search_market_sizing(domain: str, market: str) -> MarketSizing
search_github_trends(domain: str) -> Dict[str, Any]
search_industry_news(domain: str, market: str) -> List[Dict[str, str]]
verify_research(research_summary: Dict) -> bool
```

### StateManager Domain Methods

```python
save_domain_analysis(domain_data: dict) -> None
get_domain_analysis() -> dict
save_domain_research(research_data: dict) -> None
get_domain_research() -> dict
save_domain_insights(insights_data: dict) -> None
get_domain_insights() -> dict
save_domain_prompts(prompts_data: dict) -> None
get_domain_prompts() -> dict
```

---

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review test logs in `test_domain_research.py`
3. Enable DEBUG logging: `LOG_LEVEL=DEBUG` in `.env`
4. Check Redis connection: `redis-cli ping` should return "PONG"
5. Validate API keys: Check `.env` for correct values

---

**Implementation complete! Domain research is now integrated into the CEO Agent workflow.**
