#!/usr/bin/env python
"""
Minimal test to identify QA stall point.
Run: python test_qa_stall.py
"""

import sys
import threading
import time
import logging
from config import Config
from message_bus import MessageBus
from state_manager import StateManager
from llm_client import LLMClient
from agents.ceo_agent import CEOAgent
from agents.product_agent import ProductAgent
from agents.engineer_agent import EngineerAgent
from agents.marketing_agent import MarketingAgent
from agents.qa_agent import QAAgent
from tools.slack_tool import SlackTool
from tools.github_tool import GitHubTool
from tools.email_tool import EmailTool

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger("test_qa_stall")

def run_agent_in_thread(agent_class, agent_name, provider, model, api_key, tools):
    """Run an agent in a separate thread"""
    try:
        bus = MessageBus()
        bus.set_session_name("test_qa_stall_session")
        
        llm = LLMClient(provider, model, api_key=api_key)
        
        if agent_name == "engineer":
            agent = agent_class(llm, bus, GitHubTool())
        elif agent_name == "marketing":
            agent = agent_class(llm, bus, SlackTool(), EmailTool())
        elif agent_name == "qa":
            agent = agent_class(llm, bus, GitHubTool())
        else:
            agent = agent_class(llm, bus)
        
        logger.info(f"Agent {agent_name} started. Entering listen loop...")
        agent.listen_and_act()
    except Exception as e:
        logger.error(f"Agent {agent_name} failed: {e}", exc_info=True)

def main():
    logger.info("=" * 80)
    logger.info("Starting minimal QA stall test...")
    logger.info("=" * 80)
    
    # Create shared message bus and state
    bus = MessageBus()
    bus.set_session_name("test_qa_stall_session")
    state = StateManager()
    state.set_session_name(bus.session_name)
    
    # Start sub-agents in threads
    logger.info("\n[INIT] Starting sub-agents in background threads...")
    agents_config = [
        (ProductAgent, "product", "groq", Config.GROQ_MODEL_PM, 
         Config.GROQ_API_KEY_PM or Config.GROQ_API_KEY, None),
        (EngineerAgent, "engineer", "groq", Config.GROQ_MODEL_ENGINEER,
         Config.GROQ_API_KEY_ENGINEER or Config.GROQ_API_KEY, GitHubTool()),
        (MarketingAgent, "marketing", "groq", Config.GROQ_MODEL_PM,
         Config.GROQ_API_KEY_PM or Config.GROQ_API_KEY, (SlackTool(), EmailTool())),
        (QAAgent, "qa", "groq", Config.GROQ_MODEL_QA,
         Config.GROQ_API_KEY_QA or Config.GROQ_API_KEY, GitHubTool()),
    ]
    
    threads = []
    for agent_class, agent_name, provider, model, api_key, tools in agents_config:
        t = threading.Thread(
            target=run_agent_in_thread,
            args=(agent_class, agent_name, provider, model, api_key, tools),
            daemon=True
        )
        t.start()
        threads.append(t)
        logger.info(f"[INIT] Thread started for {agent_name}")
        time.sleep(0.5)  # Stagger startup
    
    logger.info(f"[INIT] Waiting 2 seconds for all agents to be ready...")
    time.sleep(2)
    
    # Now run CEO in main thread
    logger.info("\n[CEO] Starting CEO agent in main thread...")
    llm_ceo = LLMClient("groq", Config.GROQ_MODEL_CEO or "llama-3.3-70b-versatile",
                        api_key=Config.GROQ_API_KEY_CEO or Config.GROQ_API_KEY)
    ceo = CEOAgent(llm_ceo, bus, state, SlackTool())
    
    startup_idea = "A mobile app that connects students with local tutors"
    logger.info(f"\n[CEO] Starting project with idea: {startup_idea}")
    logger.info("[CEO] Calling start_project()...")
    
    try:
        ceo.start_project(startup_idea)
        logger.info("[CEO] start_project() completed. Entering listen loop...")
    except Exception as e:
        logger.error(f"[CEO] start_project() failed: {e}", exc_info=True)
        return
    
    # CEO listens for responses
    logger.info("[CEO] CEO now listening for agent responses...")
    timeout = 120  # 2 minutes max
    start_time = time.time()
    
    try:
        for i, message in enumerate(ceo.bus.listen_for_agent("ceo")):
            elapsed = time.time() - start_time
            logger.info(f"\n[CEO] ▶️ Message {i+1} received after {elapsed:.1f}s")
            logger.info(f"[CEO]    From: {message.from_agent}, Type: {message.message_type.name}")
            
            ceo.execute(message)
            
            # Safety check
            if elapsed > timeout:
                logger.warning(f"[CEO] Timeout! No new messages in {timeout}s. Breaking...")
                break
                
    except KeyboardInterrupt:
        logger.info("\n[CEO] Interrupted by user. Exiting...")
    except Exception as e:
        logger.error(f"\n[CEO] Error in listen loop: {e}", exc_info=True)
    
    logger.info("\n" + "=" * 80)
    logger.info("Test completed")
    logger.info("=" * 80)
    logger.info("\nReview the logs above for stall points:")
    logger.info("- Look for '[TRACE]' entries showing message flow")
    logger.info("- Look for agents that stopped responding")
    logger.info("- Check if QA ever received a TASK message")

if __name__ == "__main__":
    main()
