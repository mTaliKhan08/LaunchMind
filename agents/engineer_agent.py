import json
import logging
from agents.base_agent import BaseAgent
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.github_tool import GitHubTool

logger = logging.getLogger(__name__)

class EngineerAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, github_tool: GitHubTool):
        super().__init__("engineer", llm_client, message_bus)
        self.github = github_tool

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", "Engineer agent ready to build.")
        for message in self.bus.listen_for_agent(self.name):
            if message.message_type in [MessageType.TASK, MessageType.REVISION_REQUEST]:
                self.execute(message)

    def execute(self, message: AgentMessage):
        """Generates code and pushes to GitHub"""
        product_spec = message.payload.get("product_spec", {})
        
        self.log("info", "Building landing page based on product spec...")
        
        system_prompt = """
        You are an expert Frontend Engineer. Your task is to build a polished, modern, single-page HTML 
        landing page for a new startup.
        
        Guidelines:
        - Use modern CSS (no Tailwind, but you can use high-quality vanilla CSS with Google Fonts).
        - Include a clear headline, subheadline, features section, and a call-to-action button.
        - Ensure it is responsive and looks premium.
        - Output ONLY the HTML file content.
        """
        
        user_prompt = f"Product Specification: {json.dumps(product_spec)}"
        
        # Generate Code
        html_content = self.llm.call(system_prompt, user_prompt)
        
        # GitHub Workflow
        branch_name = f"launch-{message.message_id[:8]}"
        
        self.log("info", f"Creating branch: {branch_name}")
        self.github.create_branch(branch_name)
        
        self.log("info", "Committing landing page...")
        file_url = self.github.commit_file(
            path="index.html",
            content=html_content,
            message="Initial landing page launch",
            branch=branch_name
        )
        
        self.log("info", "Opening Pull Request...")
        pr_url = self.github.create_pull_request(
            title=f"Launch: {product_spec.get('value_proposition', 'New Startup')}",
            body="Generated landing page based on the approved product specification.",
            head=branch_name
        )
        
        # Send results back
        self.log("info", f"Build complete. PR: {pr_url}")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload={
                "html_url": file_url,
                "pr_url": pr_url,
                "branch": branch_name
            },
            parent_id=message.message_id
        )

if __name__ == "__main__":
    from config import Config
    bus = MessageBus()
    llm = LLMClient("groq", "llama-3.3-70b-versatile") # Fast for code
    github = GitHubTool()
    agent = EngineerAgent(llm, bus, github)
    agent.listen_and_act()
