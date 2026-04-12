import json
import logging
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.slack_tool import SlackTool
from tools.email_tool import EmailTool

logger = logging.getLogger(__name__)

class MarketingAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, 
                 slack_tool: SlackTool, email_tool: EmailTool):
        super().__init__("marketing", llm_client, message_bus)
        self.slack = slack_tool
        self.email = email_tool

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", "Marketing agent ready for outreach.")
        for message in self.bus.listen_for_agent(self.name):
            if message.message_type in [MessageType.TASK, MessageType.REVISION_REQUEST]:
                self.execute(message)

    def execute(self, message: AgentMessage):
        """Generates copy and takes actions on Slack/Email"""
        product_spec = message.payload.get("product_spec", {})
        pr_url = message.payload.get("pr_url", "#")
        
        self.log("info", "Generating marketing copy...")
        
        system_prompt = """
        You are a seasoned Growth Marketer and Brand Strategist. Your goal is to create a 
        high-impact marketing campaign for a new startup.
        
        Strategy Deliberation (Tree-of-Thoughts):
        1. Brand Voice: Brainstorm 3 distinct voices (e.g., Bold & Disruptive, Warm & Helpful, or Elite & Exclusive).
        2. Hook: Identify the most powerful emotional hook for the target personas.
        3. Channels: Determine why Slack and Email are the right starting points for this specific product.
        
        Output Requirements:
        - brand_identity: The chosen voice, tone, and personality.
        - campaign_logic: Reasoning behind your tagline and email copy choices.
        - tagline: Sharp, under 10 words.
        - description: Compelling value-driven description.
        - email_subject: High open-rate subject line.
        - email_body: Persuasive cold outreach body.
        - self_verification: Check against the Product Spec (is the value prop preserved?).
        
        Guardrails:
        - Avoid generic "business speak". Use vivid, specific language.
        - Ensure the tagline matches the brand voice precisely.
        """
        
        user_prompt = f"Product Specification: {json.dumps(product_spec)}"
        schema_hint = """
        { 
            "brand_identity": "...", 
            "campaign_logic": "...", 
            "tagline": "...", 
            "description": "...", 
            "email_subject": "...", 
            "email_body": "...",
            "self_verification": "..."
        }
        """
        
        copy = self.llm.call_json(system_prompt, user_prompt, schema_hint)
        
        # Slack Action
        self.log("info", "Posting to Slack...")
        self.slack.post_launch_announcement(
            tagline=copy.get("tagline"),
            description=copy.get("description"),
            pr_url=pr_url
        )
        
        # Email Action
        test_email = message.payload.get("test_email", "test@example.com")
        self.log("info", f"Sending email to {test_email}...")
        self.email.send_email(
            to_email=test_email,
            subject=copy.get("email_subject"),
            content_html=f"<p>{copy.get('email_body')}</p>"
        )
        
        # Send results back
        self.log("info", "Marketing actions complete.")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload=copy,
            parent_id=message.message_id
        )

if __name__ == "__main__":
    from config import Config
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-3-flash-preview")
    slack = SlackTool()
    email = EmailTool()
    agent = MarketingAgent(llm, bus, slack, email)
    agent.listen_and_act()
