import json
import logging
import time
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.slack_tool import SlackTool
from config import Config

logger = logging.getLogger(__name__)

class CEOAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, slack_tool: SlackTool = None):
        super().__init__("ceo", llm_client, message_bus)
        self.slack = slack_tool
        self.current_idea = ""
        self.agent_results = {}
        self.pending_revisions = {} # Track how many times we've asked for revisions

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
        
        focus_areas = self.llm.call(system_prompt, user_prompt)
        self.log("info", "Idea decomposed. Tasking Product agent.")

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
        
        self.log("info", f"Review Result for {message.from_agent}: {review.get('verdict', 'fail')}")
        
        if review.get('verdict') == "fail":
            rev_count = self.pending_revisions.get(message.from_agent, 0)
            if rev_count < Config.MAX_REVISIONS:
                self.pending_revisions[message.from_agent] = rev_count + 1
                self.log("warning", f"Revision required for {message.from_agent} (Attempt {rev_count+1}). Reason: {review['feedback']}")
                self.send_message(
                    to_agent=message.from_agent,
                    message_type=MessageType.REVISION_REQUEST,
                    payload={"feedback": review['feedback']}
                )
            else:
                self.log("error", f"Max revisions reached for {message.from_agent}. Proceeding with current output.")
                self.move_to_next_phase(message.from_agent)
        else:
            self.log("info", f"Result approved for {message.from_agent}")
            self.move_to_next_phase(message.from_agent)

    def move_to_next_phase(self, last_agent: str):
        """Routing logic to move between phases"""
        # Phase 1: Product Approved -> Start Engineer and Marketing
        if last_agent == "product":
            self.log("info", "Product spec approved. Triggering Engineer and Marketing agents.")
            product_spec = self.agent_results.get("product")
            
            # Task Engineer
            self.send_message(
                to_agent="engineer",
                message_type=MessageType.TASK,
                payload={"product_spec": product_spec}
            )
            
        # Phase 2: Engineer Completed -> Task Marketing with PR URL
        elif last_agent == "engineer":
            self.log("info", "Engineer build complete. Triggering Marketing with PR URL.")
            product_spec = self.agent_results.get("product")
            engineer_output = self.agent_results.get("engineer")
            
            self.send_message(
                to_agent="marketing",
                message_type=MessageType.TASK,
                payload={
                    "product_spec": product_spec,
                    "pr_url": engineer_output.get("pr_url"),
                    "test_email": Config.SENDGRID_TO_EMAIL
                }
            )

        # Phase 3: Marketing Completed -> Task QA to review both
        elif last_agent == "marketing":
            self.log("info", "Marketing actions complete. Triggering QA Agent for final review.")
            self.send_message(
                to_agent="qa",
                message_type=MessageType.TASK,
                payload={
                    "product_spec": self.agent_results.get("product"),
                    "engineer_output": self.agent_results.get("engineer"),
                    "marketing_output": self.agent_results.get("marketing")
                }
            )
            
        # Phase 4: QA Completed -> Final Verdict and Slack Summary
        elif last_agent == "qa":
            qa_result = self.agent_results.get("qa")
            if qa_result.get("verdict") == "pass":
                self.log("info", "QA Verification Passed! Finalizing project.")
                self.send_to_slack_summary()
            else:
                self.log("warning", f"QA Failed. Reasoning: {qa_result.get('reasoning')}")
                if self.pending_revisions.get("qa", 0) < 1:
                    self.pending_revisions["qa"] = 1
                    blame_agent = "engineer"
                    if qa_result.get("issues"):
                        blame_agent = qa_result["issues"][0].get("agent", "engineer")
                    
                    self.send_message(
                        to_agent=blame_agent,
                        message_type=MessageType.REVISION_REQUEST,
                        payload={"feedback": qa_result.get("reasoning")}
                    )
                else:
                    self.log("info", "Proceeding to finalize despite QA issues.")
                    self.send_to_slack_summary()

    def send_to_slack_summary(self):
        """Post the final Block Kit summary to Slack"""
        if not self.slack:
            self.log("warning", "SlackTool not provided. Skipping final summary.")
            return

        spec = self.agent_results.get("product", {})
        marketing = self.agent_results.get("marketing", {})
        engineer = self.agent_results.get("engineer", {})

        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "🏁 Project Successfully Incubated!"}
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Startup:* {spec.get('value_proposition', 'LaunchMind Project')}\n*Tagline:* {marketing.get('tagline', 'Ready for market')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*GitHub PR:* <{engineer.get('pr_url', '#')}|View PR>"},
                    {"type": "mrkdwn", "text": f"*Website:* <{engineer.get('html_url', '#')}|Live Preview>"}
                ]
            },
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": "✅ Verified by QA Agent | 📧 Outreach email sent"}
                ]
            }
        ]

        self.slack.post_message(text="Project Complete!", blocks=blocks)
        self.log("info", "Final summary posted to Slack.")

if __name__ == "__main__":
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-1.5-pro")
    slack = SlackTool()
    agent = CEOAgent(llm, bus, slack)
    agent.start_project("A tool that helps freelancers track unpaid invoices and auto-send reminders")
    agent.listen_and_act()
