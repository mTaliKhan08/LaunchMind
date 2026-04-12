#!/usr/bin/env python
"""
Domain Research Integration Test

This script demonstrates the new domain research workflow in CEOAgent.
It tests:
1. Domain classification
2. Tree-of-Thoughts domain angle research
3. External domain research (ReAct pattern)
4. Domain insights generation
5. Domain-specific prompt creation

Usage:
    python test_domain_research.py [--startup-idea "Your idea here"]

Example:
    python test_domain_research.py --startup-idea "AI-powered expense manager for freelancers"
"""

import sys
import logging
from config import Config
from llm_client import LLMClient
from message_bus import MessageBus
from state_manager import StateManager
from tools.slack_tool import SlackTool
from agents.ceo_agent import CEOAgent

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_domain_research():
    """Test the complete domain research workflow"""
    
    # Parse command line arguments
    startup_idea = "AI-powered expense manager for freelancers"
    if len(sys.argv) > 2 and sys.argv[1] == "--startup-idea":
        startup_idea = sys.argv[2]
    
    logger.info("=" * 80)
    logger.info("Domain Research Workflow Test")
    logger.info("=" * 80)
    
    # Initialize components
    logger.info("Initializing components...")
    
    message_bus = MessageBus()
    state_manager = StateManager()
    state_manager.set_session_name("test_domain_research")
    
    # Use Gemini as LLM provider
    llm_client = LLMClient("gemini", "gemini-3-flash-preview")
    
    slack_tool = SlackTool() if Config.SLACK_BOT_TOKEN else None
    if not slack_tool:
        logger.warning("Slack tool not configured - will skip Slack posting")
    
    # Create CEO agent
    ceo = CEOAgent(llm_client, message_bus, state_manager, slack_tool)
    
    logger.info(f"\n📌 Startup Idea: {startup_idea}\n")
    
    # ==================== Test Phase 1: Domain Classification ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 1: Domain Classification")
    logger.info("=" * 80)
    
    try:
        domain_analysis = ceo.classify_domain(startup_idea)
        logger.info(f"✅ Domain Classification successful!")
        logger.info(f"   Category: {domain_analysis.category}")
        logger.info(f"   Primary Market: {domain_analysis.primary_market}")
        logger.info(f"   Secondary Markets: {domain_analysis.secondary_markets}")
        logger.info(f"   Confidence: {domain_analysis.confidence}")
    except Exception as e:
        logger.error(f"❌ Domain classification failed: {e}")
        return False
    
    # ==================== Test Phase 2: Domain Angle Research ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 2: Domain Angle Research (Tree-of-Thoughts)")
    logger.info("=" * 80)
    
    try:
        angle_summary = ceo.research_domain_angles(domain_analysis)
        logger.info(f"✅ Domain angle research successful!")
        logger.info(f"   Result: {angle_summary}")
    except Exception as e:
        logger.error(f"❌ Domain angle research failed: {e}")
        return False
    
    # ==================== Test Phase 3: External Domain Research ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 3: External Domain Research (ReAct)")
    logger.info("=" * 80)
    
    try:
        domain_research = ceo.research_domain(domain_analysis)
        logger.info(f"✅ Domain research successful!")
        logger.info(f"   Competitors found: {len(domain_research.competitors)}")
        if domain_research.competitors:
            for i, comp in enumerate(domain_research.competitors[:3], 1):
                logger.info(f"     {i}. {comp.name}")
        
        logger.info(f"   Tech Stack:")
        logger.info(f"     Backend: {domain_research.tech_stack.backend}")
        logger.info(f"     Frontend: {domain_research.tech_stack.frontend}")
        logger.info(f"   Market Opportunities: {domain_research.market_sizing.opportunity_size[:100]}...")
        logger.info(f"   Industry News Items: {len(domain_research.industry_news)}")
    except Exception as e:
        logger.error(f"❌ Domain research failed: {e}")
        # Don't return False yet - continue with insights generation
    
    # ==================== Test Phase 4: Domain Insights ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 4: Domain Insights Generation")
    logger.info("=" * 80)
    
    try:
        domain_insights = ceo.generate_domain_insights(domain_analysis, domain_research)
        logger.info(f"✅ Domain insights generated successfully!")
        logger.info(f"   Key Competitors: {', '.join(domain_insights.key_competitors)}")
        logger.info(f"   Positioning Opportunity: {domain_insights.positioning_opportunity[:100]}...")
        logger.info(f"   Recommended Tech: {', '.join(domain_insights.recommended_tech)}")
        logger.info(f"   Domain Risks: {'; '.join(domain_insights.domain_risks)}")
        logger.info(f"   Domain Opportunities: {'; '.join(domain_insights.domain_opportunities)}")
        logger.info(f"   Competitive Advantage: {domain_insights.competitive_advantage[:100] if domain_insights.competitive_advantage else 'N/A'}...")
    except Exception as e:
        logger.error(f"❌ Domain insights generation failed: {e}")
        return False
    
    # ==================== Test Phase 5: Domain-Specific Prompts ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 5: Domain-Specific Prompts Creation")
    logger.info("=" * 80)
    
    try:
        domain_prompts = ceo.create_domain_prompts(domain_analysis, domain_insights)
        logger.info(f"✅ Domain prompts created successfully!")
        logger.info(f"   Product Agent Prompt: {domain_prompts.product_prompt[:100]}...")
        logger.info(f"   Engineer Agent Prompt: {domain_prompts.engineer_prompt[:100]}...")
        logger.info(f"   Marketing Agent Prompt: {domain_prompts.marketing_prompt[:100]}...")
        logger.info(f"   QA Agent Prompt: {domain_prompts.qa_prompt[:100]}...")
    except Exception as e:
        logger.error(f"❌ Domain prompts creation failed: {e}")
        return False
    
    # ==================== Test Phase 6: State Persistence ====================
    logger.info("\n" + "=" * 80)
    logger.info("TEST 6: State Persistence")
    logger.info("=" * 80)
    
    try:
        ceo._save_domain_state()
        logger.info(f"✅ Domain state saved successfully!")
        
        # Verify state retrieval
        retrieved_analysis = state_manager.get_domain_analysis()
        if retrieved_analysis:
            logger.info(f"✅ Domain analysis retrieved: {retrieved_analysis.get('category', 'N/A')}")
        
        retrieved_insights = state_manager.get_domain_insights()
        if retrieved_insights:
            logger.info(f"✅ Domain insights retrieved: {len(retrieved_insights.get('key_competitors', []))} competitors")
        
    except Exception as e:
        logger.error(f"❌ State persistence failed: {e}")
        return False
    
    # ==================== Summary ====================
    logger.info("\n" + "=" * 80)
    logger.info("✅ ALL TESTS PASSED!")
    logger.info("=" * 80)
    logger.info("\nDomain Research Workflow Summary:")
    logger.info(f"  • Domain: {domain_analysis.category}")
    logger.info(f"  • Market: {domain_analysis.primary_market}")
    logger.info(f"  • Competitors Identified: {len(domain_research.competitors)}")
    logger.info(f"  • Tech Stack Recommended: {domain_research.tech_stack.backend}")
    logger.info(f"  • Domain Insights Generated: {len(domain_insights.domain_opportunities)} opportunities identified")
    logger.info(f"  • Agent Prompts Created: 4 domain-specific prompts generated")
    logger.info(f"  • State Saved: All domain research persisted to Redis")
    logger.info("\n" + "=" * 80)
    
    return True


def test_start_project_with_domain():
    """Test the full start_project workflow with domain research"""
    
    logger.info("\n" + "=" * 80)
    logger.info("INTEGRATION TEST: Full start_project() with Domain Research")
    logger.info("=" * 80)
    
    startup_idea = "Marketplace for connecting freelance designers with small businesses"
    
    logger.info(f"\n📌 Startup Idea: {startup_idea}\n")
    
    # Initialize components
    message_bus = MessageBus()
    state_manager = StateManager()
    state_manager.set_session_name("test_full_project")
    
    llm_client = LLMClient("gemini", "gemini-3-flash-preview")
    slack_tool = SlackTool() if Config.SLACK_BOT_TOKEN else None
    
    # Create CEO agent
    ceo = CEOAgent(llm_client, message_bus, state_manager, slack_tool)
    
    try:
        # This will trigger the full domain research + project initialization
        logger.info("Calling start_project() with full domain research integration...")
        ceo.start_project(startup_idea)
        logger.info("✅ start_project() completed successfully with domain research!")
        
        # Verify all components were initialized
        if ceo.domain_analysis:
            logger.info(f"✅ Domain analysis: {ceo.domain_analysis.category}")
        if ceo.domain_insights:
            logger.info(f"✅ Domain insights: {len(ceo.domain_insights.key_competitors)} competitors")
        if ceo.domain_prompts:
            logger.info(f"✅ Domain prompts: Created for all agents")
        
        return True
    except Exception as e:
        logger.error(f"❌ start_project() integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    logger.info("Starting Domain Research Workflow Tests...\n")
    
    # Run individual component tests
    success1 = test_domain_research()
    
    if success1:
        # Run full integration test
        success2 = test_start_project_with_domain()
        
        if success2:
            logger.info("\n" + "🎉" * 40)
            logger.info("ALL DOMAIN RESEARCH TESTS PASSED!")
            logger.info("🎉" * 40)
            sys.exit(0)
    
    logger.error("\n❌ Tests failed")
    sys.exit(1)
