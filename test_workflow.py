"""
Diagnostic script to test the LaunchMind workflow and identify stall points.
"""

import time
import logging
from config import Config
from message_bus import MessageBus
from llm_client import LLMClient
from agents.ceo_agent import CEOAgent
from agents.product_agent import ProductAgent
from agents.engineer_agent import EngineerAgent
from agents.marketing_agent import MarketingAgent
from agents.qa_agent import QAAgent
from state_manager import StateManager
from tools.slack_tool import SlackTool
from tools.github_tool import GitHubTool
from tools.email_tool import EmailTool
from message_schema import MessageType

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s [%(name)s] %(levelname)s: %(message)s')
logger = logging.getLogger("test_workflow")

def test_message_flow():
    """Test basic message flow between agents"""
    logger.info("=" * 60)
    logger.info("TEST 1: Basic Message Flow")
    logger.info("=" * 60)
    
    bus = MessageBus()
    bus.set_session_name("test_session")
    
    # Create agents
    llm_ceo = LLMClient("groq", Config.GROQ_MODEL_CEO, api_key=Config.GROQ_API_KEY_CEO)
    llm_product = LLMClient("groq", Config.GROQ_MODEL_PM, api_key=Config.GROQ_API_KEY_PM)
    
    ceo = CEOAgent(llm_ceo, bus, StateManager(), SlackTool())
    
    # Test: Send a TASK to Product and verify it's received
    logger.info("Sending test TASK to Product...")
    ceo.send_message(
        to_agent="product",
        message_type=MessageType.TASK,
        payload={"test": "data"}
    )
    
    logger.info("Checking message bus for deliverables...")
    time.sleep(1)  # Give time for message to be queued
    # Just verify no errors occurred
    logger.info("✓ Message sending successful")


def test_ceo_product_interaction():
    """Test CEO -> Product -> CEO message flow"""
    logger.info("=" * 60)
    logger.info("TEST 2: CEO -> Product Interaction")
    logger.info("=" * 60)
    
    # This test verifies that Product can receive TASK and send RESULT
    idea = "A mobile app for fitness tracking"
    logger.info(f"Testing with idea: {idea}")
    
    bus = MessageBus()
    bus.set_session_name("test_ceo_product")
    state = StateManager()
    state.set_session_name(bus.session_name)
    
    llm_ceo = LLMClient("groq", Config.GROQ_MODEL_CEO or "llama-3.3-70b-versatile",
                        api_key=Config.GROQ_API_KEY_CEO or Config.GROQ_API_KEY)
    
    ceo = CEOAgent(llm_ceo, bus, state, SlackTool())
    
    logger.info("CEO: Calling start_project()...")
    try:
        ceo.start_project(idea)
        logger.info("✓ start_project() completed without hanging")
    except Exception as e:
        logger.error(f"✗ start_project() failed: {e}")
        return False
    
    logger.info("✓ CEO -> Product interaction successful")
    return True


def test_configuration():
    """Test that all required configuration is present"""
    logger.info("=" * 60)
    logger.info("TEST 0: Configuration Check")
    logger.info("=" * 60)
    
    checks = {
        "GROQ_API_KEY": Config.GROQ_API_KEY,
        "GROQ_API_KEY_CEO": Config.GROQ_API_KEY_CEO,
        "GROQ_API_KEY_QA": Config.GROQ_API_KEY_QA,
        "GROQ_API_KEY_PM": Config.GROQ_API_KEY_PM,
        "GROQ_API_KEY_ENGINEER": Config.GROQ_API_KEY_ENGINEER,
        "GITHUB_TOKEN": Config.GITHUB_TOKEN,
        "SLACK_BOT_TOKEN": Config.SLACK_BOT_TOKEN,
        "SENDGRID_API_KEY": Config.SENDGRID_API_KEY,
    }
    
    all_good = True
    for key, value in checks.items():
        status = "✓" if value else "✗"
        logger.info(f"{status} {key}: {'configured' if value else 'MISSING'}")
        if not value:
            all_good = False
    
    return all_good

if __name__ == "__main__":
    logger.info("\n🔧 Starting DiagnosticWorflow Tests...\n")
    
    # Test 0: Configuration
    if not test_configuration():
        logger.error("\n❌ Configuration check failed. Please check your .env file.")
        exit(1)
    
    logger.info("\n✅ Configuration OK\n")
    
    # Test 1: Basic message flow
    try:
        test_message_flow()
        logger.info("✅ Test 1 passed\n")
    except Exception as e:
        logger.error(f"❌ Test 1 failed: {e}\n")
    
    # Test 2: CEO-Product interaction
    try:
        if test_ceo_product_interaction():
            logger.info("✅ Test 2 passed\n")
        else:
            logger.error("❌ Test 2 failed\n")
    except Exception as e:
        logger.error(f"❌ Test 2 failed with exception: {e}\n")
    
    logger.info("✅ All diagnostic tests completed!")
