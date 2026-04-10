import json
import logging
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.github_tool import GitHubTool

logger = logging.getLogger(__name__)

class QAAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, github_tool: GitHubTool):
        super().__init__("qa", llm_client, message_bus)
        self.github = github_tool

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", "QA agent ready for review.")
        for message in self.bus.listen_for_agent(self.name):
            if message.message_type == MessageType.TASK:
                self.execute(message)

    def execute(self, message: AgentMessage):
        """Reviews HTML code and Marketing copy"""
        product_spec = message.payload.get("product_spec", {})
        engineer_output = message.payload.get("engineer_output", {}) # pr_url, html_content
        marketing_output = message.payload.get("marketing_output", {}) # tagline, description, email
        
        pr_url = engineer_output.get("pr_url", "")
        pr_number = self._extract_pr_number(pr_url)
        
        self.log("info", f"Reviewing PR #{pr_number} and marketing copy...")
        
        system_prompt = """
        You are a meticulous Quality Assurance and Reviewer Agent.
        Your goal is to evaluate if the Engineer's code and Marketing's copy match the Product Specification.
        
        Evaluation Criteria:
        1. Is the HTML polished and modern?
        2. Are the features from the spec actually mentioned?
        3. Is the marketing tagline and body compelling and consistent?
        
        Respond with JSON:
        {
            "verdict": "pass" | "fail",
            "reasoning": "Overall summary of the review.",
            "issues": [
                {"agent": "engineer" | "marketing", "description": "Specific issue details", "severity": "high"|"low"}
            ],
            "github_comment": "A brief comment to post on the PR."
        }
        """
        
        user_prompt = f"""
        Product Spec: {json.dumps(product_spec)}
        Engineer HTML: {engineer_output.get('html_content', 'NA')}
        Marketing Copy: {json.dumps(marketing_output)}
        """
        
        schema_hint = "{ 'verdict': 'pass'|'fail', 'reasoning': '...', 'issues': [], 'github_comment': '...' }"
        
        # Call LLM for Review
        review = self.llm.call_json(system_prompt, user_prompt, schema_hint)
        
        # Post to GitHub if PR available
        if pr_number:
            self.log("info", f"Posting review comment to PR #{pr_number}")
            self.github.post_pr_comment(pr_number, review.get("github_comment", "Review completed by QA Agent."))
        
        # Send review result back to CEO
        self.log("info", f"Review complete. Verdict: {review.get('verdict')}")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload=review,
            parent_id=message.message_id
        )

    def _extract_pr_number(self, pr_url: str):
        """Simple helper to get PR number from URL"""
        try:
            return int(pr_url.split("/")[-1])
        except (ValueError, IndexError, AttributeError):
            return None

if __name__ == "__main__":
    from config import Config
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-1.5-pro")
    github = GitHubTool()
    agent = QAAgent(llm, bus, github)
    agent.listen_and_act()
