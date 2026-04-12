import json
import logging
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient

logger = logging.getLogger(__name__)

class ProductAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus):
        super().__init__("product", llm_client, message_bus)

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", "Product agent standing by for tasks...")
        for message in self.bus.listen_for_agent(self.name):
            if message.message_type in [MessageType.TASK, MessageType.REVISION_REQUEST]:
                self.execute(message)

    def execute(self, message: AgentMessage):
        """Generates a product specification from the startup idea"""
        startup_idea = message.payload.get("idea", "")
        focus_areas = message.payload.get("focus_areas", "No specific focus areas provided.")
        
        self.log("info", f"Generating product spec for idea: {startup_idea}")
        
        system_prompt = """
        You are a world-class Product Strategist. Your task is to transform a startup idea into a 
        comprehensive Product Specification that serves as a single source of truth for the team.
        
        Deliberation Strategy (Tree-of-Thoughts):
        1. Explore 3 distinct product directions (e.g., MVP-minimalist, Feature-rich, or Niche-focused).
        2. Evaluate each for technical feasibility, market desirability, and viability.
        3. Document your thought process for why you chose the final direction.
        
        Output Requirements:
        - value_proposition: A sharp, compelling "one-liner".
        - market_analysis: Analysis of the target market and potential competitors.
        - competitive_advantage: What makes this startup unique?
        - personas: Detailed target users.
        - features: Prioritized list (1-5).
        - thought_exploration: A summary of the 3 paths you explored and the selection logic.
        - self_verification: A self-check against the original startup idea.
        
        Guardrails (Anti-Goals):
        - Do NOT include generic features like "Login/Signup" unless they are unique.
        - Do NOT hallucinate technologies that are not standard for web development.
        """
        
        user_prompt = f"Startup Idea: {startup_idea}\nFocus Areas: {focus_areas}"
        schema_hint = """
        { 
            "thought_exploration": "...", 
            "value_proposition": "...", 
            "market_analysis": "...",
            "competitive_advantage": "...",
            "personas": [], 
            "features": [], 
            "user_stories": [],
            "self_verification": "..."
        }
        """
        
        # Call LLM
        spec = self.llm.call_json(system_prompt, user_prompt, schema_hint)
        
        if "error" in spec:
            self.log("error", f"LLM failed to generate valid product spec: {spec['error']}")
            self.send_message(
                to_agent="ceo",
                message_type=MessageType.ERROR,
                payload={"error": "JSON_PARSE_FAILURE", "raw_response": spec.get("raw")}
            )
            return

        # Send results back to CEO for review and orchestration
        # CEO will then task Engineer and Marketing with the product spec
        self.log("info", "Product spec generated. Sending result back to CEO.")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload=spec,
            parent_id=message.message_id
        )
        
        # Confirm task completion
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.CONFIRMATION,
            payload={"status": "spec_ready"}
        )

if __name__ == "__main__":
    from config import Config
    # Simple standalone run for testing
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-3-flash-preview") # Default to Gemini Flash for speed
    agent = ProductAgent(llm, bus)
    agent.listen_and_act()
