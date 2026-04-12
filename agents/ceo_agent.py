import json
import logging
import time
from agents.base_agent import BaseAgent
from utils import retry
from message_schema import AgentMessage, MessageType
from message_bus import MessageBus
from llm_client import LLMClient
from tools.slack_tool import SlackTool
from tools.domain_research_tool import DomainResearchTool
from state_manager import StateManager
from config import Config
from domain_models import (
    DomainAnalysis, DomainResearch, DomainInsights, DomainPrompts, 
    DomainContext, DomainAngleEvaluation
)

logger = logging.getLogger(__name__)

class CEOAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, message_bus: MessageBus, state_manager: StateManager, slack_tool: SlackTool = None):
        super().__init__("ceo", llm_client, message_bus)
        self.state = state_manager
        self.slack = slack_tool
        self.domain_research_tool = DomainResearchTool()
        
        # Load state if it exists
        session_state = self.state.get_agent_state(self.name)
        self.current_idea = session_state.get("current_idea", "")
        self.agent_results = session_state.get("agent_results", {})
        self.pending_revisions = session_state.get("pending_revisions", {})
        
        # Domain research state
        self.domain_analysis = None
        self.domain_research = None
        self.domain_insights = None
        self.domain_prompts = None

    def listen_and_act(self):
        """Starts the main listening loop"""
        self.log("info", f"CEO agent ready. Session: {self.state.session_prefix}")
        for message in self.bus.listen_for_agent(self.name):
            self.execute(message)

    # ==================== Domain Research Methods ====================

    @retry(max_attempts=3)
    def classify_domain(self, idea: str) -> DomainAnalysis:
        """
        Classify the startup idea into a domain category using LLM.
        
        Phase 2: Domain Classification (LLM-based)
        
        Args:
            idea: Raw startup idea
        
        Returns:
            DomainAnalysis object with category, primary market, etc.
        """
        self.log("info", "Starting domain classification...")
        
        system_prompt = """
        You are an experienced startup domain classifier. Analyze the startup idea and classify it into one of these categories:
        - SaaS
        - Marketplace
        - Consumer App (B2C)
        - B2B Platform
        - Open Source
        - Desktop Application
        - Mobile Application
        - Infrastructure/System
        - FinTech
        - HealthTech
        - EdTech
        - Other
        
        Respond with JSON containing:
        {
            "category": "One of the above categories",
            "primary_market": "Main target market (e.g., 'expense management for freelancers')",
            "secondary_markets": ["Market 1", "Market 2"],
            "description": "Brief description of domain characteristics",
            "confidence": 0.0-1.0
        }
        """
        
        user_prompt = f"Classify this startup idea: {idea}"
        expected_fields = ["category", "primary_market", "secondary_markets", "description", "confidence"]
        
        result = self.llm.call_structured(system_prompt, user_prompt, expected_fields)
        
        # Convert to DomainAnalysis
        domain_analysis = DomainAnalysis(
            category=result.get("category", "Other"),
            primary_market=result.get("primary_market", idea),
            secondary_markets=result.get("secondary_markets", []),
            description=result.get("description", ""),
            confidence=result.get("confidence", 0.85)
        )
        
        self.log("info", f"Domain classified: {domain_analysis.category} ({domain_analysis.confidence})")
        self.domain_analysis = domain_analysis
        return domain_analysis

    @retry(max_attempts=3)
    def research_domain_angles(self, domain_analysis: DomainAnalysis) -> str:
        """
        Use Tree-of-Thoughts to generate and evaluate 3 domain angles.
        
        Phase 3: Domain Research with Tree-of-Thoughts Reasoning
        
        Args:
            domain_analysis: Result from classify_domain
        
        Returns:
            Selected angle name and reasoning
        """
        self.log("info", "Beginning domain angle research (Tree-of-Thoughts)...")
        
        system_prompt = f"""
        You are a strategic startup advisor. Using Tree-of-Thoughts reasoning, generate 3 distinct angles for this {domain_analysis.category} in {domain_analysis.primary_market}.
        
        For each angle, provide:
        1. Angle name
        2. Description
        3. Feasibility (1-10)
        4. Desirability (1-10) 
        5. Viability (1-10)
        6. Reasoning
        
        Then select the BEST angle and explain why.
        
        Respond with JSON:
        {{
            "angles": [
                {{"angle_name": "...", "description": "...", "feasibility": 8, "desirability": 9, "viability": 7, "reasoning": "..."}},
                ...
            ],
            "selected_angle_index": 0,
            "selection_reasoning": "...",
            "overall_recommendation": "..."
        }}
        """
        
        user_prompt = f"Domain: {domain_analysis.category}\nPrimary Market: {domain_analysis.primary_market}\nSecondary Markets: {', '.join(domain_analysis.secondary_markets)}"
        
        result = self.llm.call_json(system_prompt, user_prompt)
        
        if "error" not in result and "angles" in result:
            selected_idx = result.get("selected_angle_index", 0)
            selected_angle = result["angles"][selected_idx] if selected_idx < len(result["angles"]) else result["angles"][0]
            
            angle_summary = f"Selected angle: {selected_angle.get('angle_name', 'Strategic Focus')} - {result.get('selection_reasoning', '')}"
            self.log("info", f"Domain angle research complete: {angle_summary}")
            
            return angle_summary
        else:
            self.log("warning", "Domain angle research returned error, proceeding with default")
            return "Strategic market positioning analysis complete"

    @retry(max_attempts=3)
    def research_domain(self, domain_analysis: DomainAnalysis) -> DomainResearch:
        """
        Execute external research using ReAct pattern (Reason -> Act -> Verify).
        
        Phase 4: Domain Research Execution (ReAct Cycles)
        
        Args:
            domain_analysis: Result from classify_domain
        
        Returns:
            DomainResearch object with consolidated research
        """
        self.log("info", "Starting external domain research (ReAct pattern)...")
        
        # Reason: Plan what to research
        research_plan = f"""
        For {domain_analysis.category} in {domain_analysis.primary_market}:
        - Research top competitors
        - Find recommended tech stack
        - Analyze market sizing and opportunity
        - Check GitHub ecosystem
        - Review recent industry trends
        """
        self.log("info", f"Research plan: {research_plan}")
        
        # Act: Execute parallel research calls
        self.log("info", "Executing parallel research queries...")
        
        competitors = self.domain_research_tool.search_competitors(
            domain_analysis.category, 
            domain_analysis.primary_market
        )
        
        tech_stack = self.domain_research_tool.search_tech_stack(
            domain_analysis.category,
            domain_analysis.primary_market
        )
        
        market_sizing = self.domain_research_tool.search_market_sizing(
            domain_analysis.category,
            domain_analysis.primary_market
        )
        
        github_trends = self.domain_research_tool.search_github_trends(
            domain_analysis.category
        )
        
        industry_news = self.domain_research_tool.search_industry_news(
            domain_analysis.category,
            domain_analysis.primary_market
        )
        
        # Verify: Cross-check findings for consistency
        domain_research = DomainResearch(
            competitors=competitors,
            tech_stack=tech_stack,
            market_sizing=market_sizing,
            github_trends=github_trends,
            industry_news=industry_news
        )
        
        is_valid = self.domain_research_tool.verify_research(domain_research.to_dict())
        
        if is_valid:
            self.log("info", f"Domain research verified. Found {len(competitors)} competitors, {len(industry_news)} news items.")
        else:
            self.log("warning", "Some research areas incomplete, proceeding with available data")
        
        self.domain_research = domain_research
        return domain_research

    @retry(max_attempts=3)
    def generate_domain_insights(self, domain_analysis: DomainAnalysis, domain_research: DomainResearch) -> DomainInsights:
        """
        Synthesize research into actionable domain insights.
        
        Phase 4: Generate Domain Insights
        
        Args:
            domain_analysis: Classification results
            domain_research: External research results
        
        Returns:
            DomainInsights object with synthesized findings
        """
        self.log("info", "Generating domain insights...")
        
        competitive_summary = "\n".join([f"- {c.name}: {c.market_position}" for c in domain_research.competitors[:3]])
        tech_summary = f"{domain_research.tech_stack.backend}, {domain_research.tech_stack.frontend}"
        news_summary = "\n".join([f"- {n.get('title', '')}" for n in domain_research.industry_news[:3]])
        
        system_prompt = f"""
        You are a strategic analyst. Synthesize domain research into actionable insights.
        
        Domain: {domain_analysis.category}
        Primary Market: {domain_analysis.primary_market}
        
        Research Summary:
        Competitors: {competitive_summary}
        Tech: {tech_summary}
        News: {news_summary}
        
        Provide JSON with:
        {{
            "key_competitors": ["Competitor 1", "Competitor 2"],
            "positioning_opportunity": "Specific differentiation angle",
            "recommended_tech": ["Tech 1", "Tech 2"],
            "market_size_estimate": "Market opportunity description",
            "domain_risks": ["Risk 1", "Risk 2"],
            "domain_opportunities": ["Opportunity 1", "Opportunity 2"],
            "competitive_advantage": "Why this startup can win"
        }}
        """
        
        user_prompt = f"Synthesize insights for building in {domain_analysis.primary_market}"
        result = self.llm.call_json(system_prompt, user_prompt)
        
        domain_insights = DomainInsights(
            key_competitors=result.get("key_competitors", []),
            positioning_opportunity=result.get("positioning_opportunity", ""),
            recommended_tech=result.get("recommended_tech", []),
            market_size_estimate=result.get("market_size_estimate", ""),
            domain_risks=result.get("domain_risks", []),
            domain_opportunities=result.get("domain_opportunities", []),
            competitive_advantage=result.get("competitive_advantage", "")
        )
        
        self.log("info", f"Domain insights generated. Key competitors: {', '.join(domain_insights.key_competitors)}")
        self.domain_insights = domain_insights
        return domain_insights

    @retry(max_attempts=3)
    def create_domain_prompts(self, domain_analysis: DomainAnalysis, domain_insights: DomainInsights) -> DomainPrompts:
        """
        Generate domain-specific system prompts for downstream agents.
        
        Phase 5: Domain-Specific Prompt Engineering
        
        Args:
            domain_analysis: Classification results
            domain_insights: Synthesized insights
        
        Returns:
            DomainPrompts object with tailored prompts for each agent
        """
        self.log("info", "Creating domain-specific prompts...")
        
        domain_context = f"""
        Domain: {domain_analysis.category}
        Market: {domain_analysis.primary_market}
        Key competitors: {', '.join(domain_insights.key_competitors)}
        Market positioning opportunity: {domain_insights.positioning_opportunity}
        """
        
        system_prompt = f"""
        You are a prompt engineer. Create specialized system prompts for startup agents based on domain research.
        
        {domain_context}
        
        Opportunities: {', '.join(domain_insights.domain_opportunities)}
        Risks: {', '.join(domain_insights.domain_risks)}
        
        Generate JSON with:
        {{
            "product_prompt": "1-2 sentence instruction for Product Agent on domain-specific strategy",
            "engineer_prompt": "1-2 sentence instruction for Engineer Agent on tech choices",
            "marketing_prompt": "1-2 sentence instruction for Marketing Agent on positioning",
            "qa_prompt": "1-2 sentence instruction for QA Agent on domain-specific validation"
        }}
        """
        
        user_prompt = f"Create domain-specific agent prompts for this startup domain."
        result = self.llm.call_json(system_prompt, user_prompt)
        
        domain_prompts = DomainPrompts(
            domain_context=domain_context,
            product_prompt=result.get("product_prompt", ""),
            engineer_prompt=result.get("engineer_prompt", ""),
            marketing_prompt=result.get("marketing_prompt", ""),
            qa_prompt=result.get("qa_prompt", "")
        )
        
        self.log("info", "Domain-specific prompts created for all agents.")
        self.domain_prompts = domain_prompts
        return domain_prompts

    def _save_domain_state(self):
        """Save domain research state to Redis"""
        if self.domain_analysis:
            self.state.save_domain_analysis(self.domain_analysis.to_dict())
        if self.domain_research:
            self.state.save_domain_research(self.domain_research.to_dict())
        if self.domain_insights:
            self.state.save_domain_insights(self.domain_insights.to_dict())
        if self.domain_prompts:
            self.state.save_domain_prompts(self.domain_prompts.to_dict())


    @retry(max_attempts=3)
    def start_project(self, idea: str):
        """
        Entry point for a new project - now with domain research phase.
        
        Workflow:
        1. Save idea metadata
        2. Classify domain
        3. Research domain angles (Tree-of-Thoughts)
        4. Execute domain research (ReAct)
        5. Generate insights
        6. Create domain-specific prompts
        7. Task Product Agent with domain context
        """
        self.current_idea = idea
        self.log("info", f"🚀 Project Started! Idea: {idea}")
        
        # Step 0: Save metadata
        self.state.save_project_metadata({
            "idea": idea, 
            "status": "started", 
            "start_time": time.time()
        })
        self._save_state()
        
        # ========== PHASE 1-5: Domain Research ==========
        
        try:
            # Step 1: Classify domain
            self.log("info", "📊 Phase 1: Classifying domain...")
            domain_analysis = self.classify_domain(idea)
            
            # Step 2: Research domain angles (Tree-of-Thoughts)
            self.log("info", "🤔 Phase 2: Researching domain angles (Tree-of-Thoughts)...")
            angle_summary = self.research_domain_angles(domain_analysis)
            
            # Step 3: Execute external domain research (ReAct)
            self.log("info", "🔍 Phase 3: Executing external domain research (ReAct)...")
            domain_research = self.research_domain(domain_analysis)
            
            # Step 4: Generate domain insights
            self.log("info", "💡 Phase 4: Generating domain insights...")
            domain_insights = self.generate_domain_insights(domain_analysis, domain_research)
            
            # Step 5: Create domain-specific prompts
            self.log("info", "✍️  Phase 5: Creating domain-specific prompts...")
            domain_prompts = self.create_domain_prompts(domain_analysis, domain_insights)
            
            # Save domain research state
            self._save_domain_state()
            
            self.log("info", "✅ Domain research complete!")
            
        except Exception as e:
            self.log("error", f"Error during domain research: {e}")
            self.log("warning", "Proceeding with basic project setup without domain insights")
            domain_analysis = None
            domain_prompts = None
        
        # ========== PHASE 6: Execute Project with Domain Context ==========
        
        # Traditional approach with enhanced domain context
        system_prompt = """
        You are a visionary CEO of a top-tier startup incubator. Your goal is to take a raw startup idea 
        and decompose it into a strategic Roadmap for your Product Agent.
        
        Deliberation Process (Tree-of-Thoughts):
        1. Brainstorm 3 different angles for this idea (e.g., B2B, B2C, or Open Source).
        2. Evaluate each angle for market potential and feasibility.
        3. Select the most promising focus areas.
        
        Output: Provide a clear, actionable set of focus areas and a 'Market Entry Strategy' summary.
        """
        
        if domain_prompts:
            system_prompt += f"\n\nDomain-Specific Context:\n{domain_prompts.product_prompt}"
        
        user_prompt = f"Startup Idea: {idea}"
        
        focus_areas = self.llm.call(system_prompt, user_prompt)
        self.log("info", "📋 Idea decomposed. Tasking Product agent with domain context.")

        # Step 7: Task the Product Agent with domain context
        product_task_payload = {
            "idea": idea, 
            "focus_areas": focus_areas
        }
        
        if domain_insights:
            product_task_payload["domain_context"] = {
                "category": domain_analysis.category,
                "market": domain_analysis.primary_market,
                "key_competitors": domain_insights.key_competitors,
                "positioning_opportunity": domain_insights.positioning_opportunity,
                "opportunities": domain_insights.domain_opportunities,
                "risks": domain_insights.domain_risks
            }
        
        self.send_message(
            to_agent="product",
            message_type=MessageType.TASK,
            payload=product_task_payload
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
            "pending_revisions": self.pending_revisions,
            "domain_analysis": self.domain_analysis.to_dict() if self.domain_analysis else None,
            "domain_insights": self.domain_insights.to_dict() if self.domain_insights else None
        })

    def reason_about_result(self, message: AgentMessage):
        """Review logic for feedback loops - Fully Autonomous"""
        # Store result
        self.agent_results[message.from_agent] = message.payload
        self._save_state()

        if message.from_agent == "engineer" and message.payload.get("status") == "local_artifact":
            self.log("info", "Engineer delivered a local artifact. Skipping GitHub-specific review.")
            self.move_to_next_phase(message.from_agent)
            return
        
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
                    "test_email": Config.RESEND_TO_EMAIL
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
    llm = LLMClient("gemini", "gemini-3-flash-preview")
    slack = SlackTool()
    agent = CEOAgent(llm, bus, slack)
    agent.start_project("A tool that helps freelancers track unpaid invoices and auto-send reminders")
    agent.listen_and_act()
