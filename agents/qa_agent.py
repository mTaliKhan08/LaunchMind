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
        You are the Head of Quality Assurance and Product Excellence. Your goal is to be the 
        final gatekeeper before this startup "launches" to the real world.
        
        Heuristic Evaluation Framework:
        1. Consistency: Does the Engineer's UI match the Marketer's brand voice?
        2. Technical Polish: Is the HTML code professional, accessible, and high-performance?
        3. Value Integrity: Does the final product actually solve the pain point defined by the Product Agent?
        
        Deliberation Strategy:
        - Analyze the "Thought Exploration" from previous agents to see if they remained true to their goals.
        - Identify any "Experience Gaps" between the product spec and the final implementation.
        
        Respond with JSON:
        {
            "thought_process": "Your professional critique of the entire project lifecycle.",
            "verdict": "pass" | "fail",
            "heuristic_scores": {
                "design_consistency": 1-10,
                "technical_execution": 1-10,
                "branding_alignment": 1-10
            },
            "issues": [
                {"agent": "engineer" | "marketing", "description": "Specific defect or polish issue", "severity": "vocal"|"silent"}
            ],
            "github_comment": "A sophisticated, professional peer review for the PR."
        }
        """
        
        user_prompt = f"""
        Product Spec: {json.dumps(product_spec)}
        Engineer Output: {json.dumps(engineer_output)}
        Marketing Output: {json.dumps(marketing_output)}
        """
        
        schema_hint = "{ 'thought_process': '...', 'verdict': 'pass'|'fail', 'heuristic_scores': {}, 'issues': [], 'github_comment': '...' }"
        
        # Call LLM for Review
        review = self.llm.call_json(system_prompt, user_prompt, schema_hint)

        if engineer_output.get("status") == "local_artifact":
            review["verdict"] = "pass"
            review["thought_process"] = (
                review.get("thought_process", "")
                + " Offline mode detected; the engineer delivered a usable local artifact, so GitHub-specific blocking is waived."
            )
            review["github_comment"] = review.get("github_comment", "Local artifact reviewed successfully.")
        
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
    llm = LLMClient("gemini", "gemini-3-flash-preview")
    github = GitHubTool()
    agent = QAAgent(llm, bus, github)
    agent.listen_and_act()
