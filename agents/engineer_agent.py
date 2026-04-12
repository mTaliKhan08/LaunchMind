import json
import logging
import os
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
        You are a Senior Full-Stack Engineer and UI/UX Specialist. Your goal is to build a 
        world-class, high-conversion landing page based on the provided Product Specification.
        
        Design Guidelines:
        - Aesthetics: Use modern design trends like Glassmorphism, deep gradients, and vibrant accents.
        - Typography: Use Google Fonts (e.g., 'Inter', 'Outfit', or 'Poppins').
        - Layout: Mobile-first, responsive, and uses semantic HTML5.
        - Premium Feel: Add CSS animations (keyframe-based) for entry effects.
        
        ReAct Logic (Reason -> Act -> Verify):
        1. Reason: Analyze the product spec and plan the UI architecture.
        2. Act: Generate the HTML and CSS (inline or in <style> tag).
        3. Verify: Check that all 5 features from the spec are visually represented.
        
        Respond with JSON containing:
        - technical_decisions: Your reasoning for the stack/structure.
        - design_reasoning: Why you chose specific colors/typography.
        - html_content: The full, complete HTML file content.
        - self_verification: Checkpoint result (does it match the spec?).
        """
        
        user_prompt = f"Product Specification: {json.dumps(product_spec)}"
        schema_hint = "{'technical_decisions': '...', 'design_reasoning': '...', 'html_content': '...', 'self_verification': '...'}"
        
        # Call LLM for JSON response
        result = self.llm.call_json(system_prompt, user_prompt, schema_hint)
        if "error" in result:
            logger.error("Engineer failed, sending fallback result to CEO")

            self.send_message(
                to_agent="ceo",
                message_type=MessageType.RESULT,
                payload={
                    "pr_url": "Error",
                    "html_url": "Error",
                    "status": "failed"
                }
            )
            return
        html_content = result.get("html_content", "<!-- Error generating content -->")
        
        if "error" in result:
             self.log("error", f"Engineer failed to generate code: {result['error']}")
             # ... error handling logic ...
        
        # GitHub Workflow
        branch_name = f"launch-{message.message_id[:8]}"

        self.log("info", f"Preparing GitHub workflow...")
        branch_result = self.github.create_branch(branch_name)

        # If branch creation failed, try initializing the repo first
        if isinstance(branch_result, str) and branch_result.startswith("Error"):
            self.log("warning", f"Branch creation failed. Attempting to initialize repository...")
            if self.github.initialize_repo():
                self.log("info", "Repository initialized. Retrying branch creation...")
                branch_result = self.github.create_branch(branch_name)
            else:
                logger.error(f"Could not initialize repository: {branch_result}")
                self._send_local_artifact(message, html_content, branch_result)
                return

        if isinstance(branch_result, str) and branch_result.startswith("Error"):
            logger.error(f"Branch creation failed: {branch_result}")
            self._send_local_artifact(message, html_content, branch_result)
            return

        self.log("info", f"Creating branch: {branch_name}")
        
        self.log("info", "Committing landing page...")

        file_url = self.github.commit_file(
            path="index.html",
            content=html_content,
            message="Initial landing page launch",
            branch=branch_name
        )
        if isinstance(file_url, str) and file_url.startswith("Error"):
            logger.error(f"Commit failed: {file_url}")
            self._send_local_artifact(message, html_content, file_url)
            return


        self.log("info", "Opening Pull Request...")
        pr_url = self.github.create_pull_request(
            title=f"Launch: {product_spec.get('value_proposition', 'New Startup')}",
            body="Generated landing page based on the approved product specification.",
            head=branch_name
        )
        if isinstance(pr_url, str) and pr_url.startswith("Error"):
            logger.error(f"PR creation failed: {pr_url}")
            self._send_local_artifact(message, html_content, pr_url)
            return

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

    def _send_local_artifact(self, message: AgentMessage, html_content: str, reason: str):
        """Persist a local HTML artifact when GitHub is unavailable."""
        output_dir = os.path.join("logs", self.bus.session_name)
        os.makedirs(output_dir, exist_ok=True)
        html_path = os.path.join(output_dir, "index.html")

        try:
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
        except Exception as e:
            logger.error(f"Failed to write local artifact: {e}")

        self.log("warning", f"GitHub workflow unavailable; saved local artifact to {html_path}. Reason: {reason}")
        self.send_message(
            to_agent="ceo",
            message_type=MessageType.RESULT,
            payload={
                "html_url": html_path,
                "pr_url": None,
                "branch": None,
                "status": "local_artifact",
                "fallback_reason": reason,
            },
            parent_id=message.message_id
        )

if __name__ == "__main__":
    from config import Config
    bus = MessageBus()
    llm = LLMClient("groq", "llama-3.1-8b-instant") # Fast for code
    github = GitHubTool()
    agent = EngineerAgent(llm, bus, github)
    agent.listen_and_act()
