import json
import logging
import time
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from config import Config

logger = logging.getLogger(__name__)

class CEOAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus):
        super().__init__("ceo", llm_client, message_bus)
        self.current_idea = ""
        self.agent_results = {}

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", "CEO agent ready and waiting for work.")
        for message in self.bus.listen_for_agent(self.name):
            self.execute(message)

    def start_project(self, idea: str):
        """Entry point for a new project"""
        self.current_idea = idea
        self.log("info", f"Project Started! Idea: {idea}")
        
        # Step 1: Decompose idea into tasks
        system_prompt = f"You are the CEO of a multi-agent startup incubator. Decompose the following idea into specific focus areas for a Product Agent."
        user_prompt = f"Startup Idea: {idea}"
        
        # Getting focus areas (simple string or JSON)
        focus_areas = self.llm.call(system_prompt, user_prompt)
        self.log("info", f"Idea decomposed. Tasking Product agent.")

        # Step 2: Task the Product Agent
        self.send_message(
            to_agent="product",
            message_type=MessageType.TASK,
            payload={"idea": idea, "focus_areas": focus_areas}
        )

    def execute(self, message: AgentMessage):
        """Handles incoming results and reasoning"""
        from_agent = message.from_agent
        m_type = message.message_type
        
        self.log("info", f"Received {m_type} from {from_agent}")

        if m_type == MessageType.RESULT:
            self.reason_about_result(message)
        elif m_type == MessageType.ERROR:
            self.log("error", f"Critical failure in {from_agent}: {message.payload}")
        elif m_type == MessageType.CONFIRMATION:
            self.log("info", f"{from_agent} confirmed: {message.payload}")

    def reason_about_result(self, message: AgentMessage):
        """Review logic for feedback loops"""
        # Store result
        self.agent_results[message.from_agent] = message.payload
        
        # CEO reasoned review (Required for marks)
        system_prompt = """
        You are a meticulous CEO. Review the following agent output for a startup. 
        Evaluate: Is it specific? Is it actionable? Does it align with the core idea?
        Respond with JSON: {"verdict": "pass"|"fail", "feedback": "Detailed reasoning here"}
        """
        user_prompt = f"Original Idea: {self.current_idea}\nAgent: {message.from_agent}\nOutput: {json.dumps(message.payload)}"
        
        # This is where the "Required Collaboration Moment" happens
        review = self.llm.call_json(system_prompt, user_prompt, "{'verdict': 'pass'|'fail', 'feedback': '...'}")
        
        self.log("info", f"Review Result for {message.from_agent}: {review['verdict']}")
        
        if review['verdict'] == "fail":
            self.log("warning", f"Revision required for {message.from_agent}. Reason: {review['feedback']}")
            self.send_message(
                to_agent=message.from_agent,
                message_type=MessageType.REVISION_REQUEST,
                payload={"feedback": review['feedback']}
            )
        else:
            self.log("info", f"Result approved for {message.from_agent}")
            self.move_to_next_phase(message.from_agent)

    def move_to_next_phase(self, last_agent: str):
        """Routing logic to move to Engineer/Marketing/QA"""
        # For Phase 2 demo, we stop here or add placeholders
        if last_agent == "product":
            self.log("info", "Product spec approved. Move to Phase 3 (Engineer/Marketing) when implemented.")
            # For now, we print a final log to show flow working
            self.send_to_slack_summary()

    def send_to_slack_summary(self):
        """Final Slack summary placeholder"""
        self.log("info", "Final summary will be posted to Slack in Phase 4.")

if __name__ == "__main__":
    # Simple standalone run
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-1.5-pro") # CEO uses Pro for reasoning
    agent = CEOAgent(llm, bus)
    
    # Simulate a trigger
    agent.start_project("A tool that helps freelancers track unpaid invoices and auto-send reminders")
    agent.listen_and_act()
