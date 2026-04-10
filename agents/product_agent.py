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
        You are a highly experienced Product Manager. Your goal is to take a startup idea and turn it into a 
        concrete product specification.
        
        You must output a structured JSON specification with:
        1. value_proposition: A single sentence describing what the product does and for whom.
        2. personas: An array of 2-3 target user personas, each with 'name', 'role', and 'pain_point'.
        3. features: An array of 5 core features, each with 'name', 'description', and 'priority' (1=highest).
        4. user_stories: An array of 3 user stories in the format 'As a [user], I want to [action] so that [benefit]'.
        
        Ensure the output is high-quality and directly addresses the core user problem.
        """
        
        user_prompt = f"Startup Idea: {startup_idea}\nFocus Areas: {focus_areas}"
        schema_hint = "{ 'value_proposition': 'string', 'personas': [], 'features': [], 'user_stories': [] }"
        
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

        # Send results
        self.log("info", "Product spec generated. Sending result back to CEO.")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload=spec,
            parent_id=message.message_id
        )
        
        # Confirm completion
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.CONFIRMATION,
            payload={"status": "spec_ready"}
        )

if __name__ == "__main__":
    from config import Config
    # Simple standalone run for testing
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-1.5-flash") # Default to Gemini Flash for speed
    agent = ProductAgent(llm, bus)
    agent.listen_and_act()
