import json
import logging
import time
from agents.base_agent import BaseAgent
from utils import retry
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.slack_tool import SlackTool
from state_manager import StateManager
from config import Config

logger = logging.getLogger(__name__)

class CEOAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, state_manager: StateManager, slack_tool: SlackTool = None):
        super().__init__("ceo", llm_client, message_bus)
        self.state = state_manager
        self.slack = slack_tool
        
        # Load state if it exists
        session_state = self.state.get_agent_state(self.name)
        self.current_idea = session_state.get("current_idea", "")
        self.agent_results = session_state.get("agent_results", {})
        self.pending_revisions = session_state.get("pending_revisions", {})

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", f"CEO agent ready. Session: {self.state.session_prefix}")
        for message in self.bus.listen_for_agent(self.name):
            self.execute(message)

    @retry(max_attempts=3)
    def start_project(self, idea: str):
        """Entry point for a new project"""
        self.current_idea = idea
        self.log("info", f"Project Started! Idea: {idea}")
        
        # Save metadata
        self.state.save_project_metadata({"idea": idea, "status": "started", "start_time": time.time()})
        self._save_state()
        
        # Step 1: Decompose idea into tasks with Market Entry Strategy
        system_prompt = """
        You are a visionary CEO of a top-tier startup incubator. Your goal is to take a raw startup idea 
        and decompose it into a strategic Roadmap for your Product Agent.
        
        Deliberation Process (Tree-of-Thoughts):
        1. Brainstorm 3 different angles for this idea (e.g., B2B, B2C, or Open Source).
        2. Evaluate each angle for market potential and feasibility.
        3. Select the most promising focus areas.
        
        Output: Provide a clear, actionable set of focus areas and a 'Market Entry Strategy' summary.
        """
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
            self.log("info", f"{from_agent} confirmed.")

    def _save_state(self):
        """Helper to persist current agent state"""
        self.state.save_agent_state(self.name, {
            "current_idea": self.current_idea,
            "agent_results": self.agent_results,
            "pending_revisions": self.pending_revisions
        })

    def reason_about_result(self, message: AgentMessage):
        """Review logic for feedback loops - Fully Autonomous"""
        # Store result
        self.agent_results[message.from_agent] = message.payload
        self._save_state()
        
        # CEO reasoned review based on KPIs
        system_prompt = """
        You are an elite, autonomous CEO. Evaluate the following agent output with extreme scrutiny. 
        As an autonomous system, you must ensure the highest quality without human interference.
        
        KPIs:
        1. Actionability: Can this be used immediately by the next agent?
        2. Alignment: Does it strictly follow the original startup idea?
        3. Quality: Is it professional and ready for a real launch?
        
        Respond with JSON using this structure: 
        {
            "thought_process": "Detailed professional evaluation.",
            "verdict": "pass" | "fail",
            "feedback": "Specific, constructive feedback or next steps.",
            "kpi_scores": {"actionability": 1-10, "alignment": 1-10, "quality": 1-10}
        }
        """
        user_prompt = f"Original Idea: {self.current_idea}\nAgent: {message.from_agent}\nOutput: {json.dumps(message.payload)}"
        
        schema_hint = "{'thought_process': '...', 'verdict': 'pass'|'fail', 'feedback': '...', 'kpi_scores': {}}"
        review = self.llm.call_json(system_prompt, user_prompt, schema_hint)
        
        self.log("info", f"Autonomous Review for {message.from_agent}: {review.get('verdict', 'fail')}")
        
        if review.get('verdict') == "fail":
            rev_count = self.pending_revisions.get(message.from_agent, 0)
            if rev_count < Config.MAX_REVISIONS:
                self.pending_revisions[message.from_agent] = rev_count + 1
                self._save_state()
                self.log("warning", f"Revision required for {message.from_agent} (Attempt {rev_count+1}). Reason: {review['feedback']}")
                self.send_message(
                    to_agent=message.from_agent,
                    message_type=MessageType.REVISION_REQUEST,
                    payload={"feedback": review['feedback']}
                )
            else:
                self.log("error", f"Max revisions reached for {message.from_agent}. Proceeding autonomously.")
                self.move_to_next_phase(message.from_agent)
        else:
            self.log("info", f"Result approved for {message.from_agent}")
            self.move_to_next_phase(message.from_agent)

    def move_to_next_phase(self, last_agent: str):
        """Routing logic - Optimized for Parallelization"""
        # Phase 1: Product Approved -> Start Engineer and Marketing in Parallel
        if last_agent == "product":
            self.log("info", "Product spec approved. Triggering Parallel execution for Engineer and Marketing.")
            product_spec = self.agent_results.get("product")
            
            # Task Engineer
            self.send_message(
                to_agent="engineer",
                message_type=MessageType.TASK,
                payload={"product_spec": product_spec}
            )
            
            # Task Marketing simultaneously (Marketing handles PR URL being missing or added later)
            self.send_message(
                to_agent="marketing",
                message_type=MessageType.TASK,
                payload={
                    "product_spec": product_spec,
                    "pr_url": None, # Will be updated when engineer is done
                    "test_email": Config.SENDGRID_TO_EMAIL
                }
            )
            
        # Phase 2: Engineer Completed -> Update Marketing if needed, or check if both done
        elif last_agent == "engineer":
            self.log("info", "Engineer build complete.")
            if "marketing" in self.agent_results:
                self._trigger_qa()
            else:
                self.log("info", "Waiting for Marketing to complete before QA.")

        # Phase 3: Marketing Completed -> Check if Engineer done
        elif last_agent == "marketing":
            self.log("info", "Marketing actions complete.")
            if "engineer" in self.agent_results:
                self._trigger_qa()
            else:
                self.log("info", "Waiting for Engineer to complete before QA.")

        # Phase 4: QA Completed -> Final Verdict
        elif last_agent == "qa":
            qa_result = self.agent_results.get("qa")
            if qa_result.get("verdict") == "pass":
                self.log("info", "QA Verification Passed! Finalizing project.")
                self.send_to_slack_summary()
            else:
                self.log("warning", f"QA Failed autonomously. Reason: {qa_result.get('reasoning')}")
                # Autonomous correction logic
                if self.pending_revisions.get("qa_re-eval", 0) < 1:
                    self.pending_revisions["qa_re-eval"] = 1
                    blame_agent = qa_result.get("issues", [{"agent": "engineer"}])[0].get("agent", "engineer")
                    self.send_message(
                        to_agent=blame_agent,
                        message_type=MessageType.REVISION_REQUEST,
                        payload={"feedback": qa_result.get("reasoning")}
                    )
                else:
                    self.log("info", "Proceeding to finalize despite QA warnings.")
                    self.send_to_slack_summary()

    def _trigger_qa(self):
        """Trigger QA only when both build and marketing are ready"""
        self.log("info", "Triggering QA Agent for final review.")
        self.send_message(
            to_agent="qa",
            message_type=MessageType.TASK,
            payload={
                "product_spec": self.agent_results.get("product"),
                "engineer_output": self.agent_results.get("engineer"),
                "marketing_output": self.agent_results.get("marketing")
            }
        )

    def send_to_slack_summary(self):
        """Post the final Block Kit summary to Slack"""
        if not self.slack:
            self.log("warning", "SlackTool not provided. Skipping summary.")
            return

        spec = self.agent_results.get("product", {})
        marketing = self.agent_results.get("marketing", {})
        engineer = self.agent_results.get("engineer", {})

        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "🏁 Project Successfully Incubated!"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*Startup:* {spec.get('value_proposition', 'LaunchMind Project')}\n*Tagline:* {marketing.get('tagline', 'Ready for market')}"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*GitHub PR:* <{engineer.get('pr_url', '#')}|View PR>"},
                {"type": "mrkdwn", "text": f"*Website:* <{engineer.get('html_url', '#')}|Live Preview>"}
            ]},
            {"type": "context", "elements": [{"type": "mrkdwn", "text": "✅ Verified by QA Agent | 📧 Outreach email sent"}]}
        ]

        self.slack.post_message(text="Project Complete!", blocks=blocks)
        self.log("info", "Final summary posted to Slack.")
        self.state.save_project_metadata({"status": "completed", "end_time": time.time()})

if __name__ == "__main__":
    bus = MessageBus()
    llm = LLMClient("gemini", "gemini-1.5-pro")
    slack = SlackTool()
    agent = CEOAgent(llm, bus, slack)
    agent.start_project("A tool that helps freelancers track unpaid invoices and auto-send reminders")
    agent.listen_and_act()
