import redis
import json
import logging
from config import Config

logger = logging.getLogger(__name__)

class StateManager:
    def __init__(self, host=Config.REDIS_HOST, port=Config.REDIS_PORT):
        self.r = redis.Redis(host=host, port=port, decode_responses=True)
        self.session_prefix = "launchmind:session:"

    def set_session_name(self, session_name: str):
        self.session_prefix = f"launchmind:session:{session_name}:"

    def save_agent_state(self, agent_name: str, state_data: dict):
        """Save an agent's current state to Redis"""
        key = f"{self.session_prefix}agent:{agent_name}"
        try:
            self.r.set(key, json.dumps(state_data))
            logger.info(f"Saved state for agent {agent_name}")
        except Exception as e:
            logger.error(f"Failed to save state for {agent_name}: {e}")

    def get_agent_state(self, agent_name: str):
        """Retrieve an agent's last saved state"""
        key = f"{self.session_prefix}agent:{agent_name}"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get state for {agent_name}: {e}")
            return {}

    def save_project_metadata(self, metadata: dict):
        """Save global project metadata"""
        key = f"{self.session_prefix}metadata"
        try:
            self.r.set(key, json.dumps(metadata))
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")

    def get_project_metadata(self):
        """Get global project metadata"""
        key = f"{self.session_prefix}metadata"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get metadata: {e}")
            return {}

    def save_domain_analysis(self, domain_data: dict):
        """Save domain analysis results"""
        key = f"{self.session_prefix}domain:analysis"
        try:
            self.r.set(key, json.dumps(domain_data))
            logger.info("Saved domain analysis")
        except Exception as e:
            logger.error(f"Failed to save domain analysis: {e}")

    def get_domain_analysis(self):
        """Get saved domain analysis"""
        key = f"{self.session_prefix}domain:analysis"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get domain analysis: {e}")
            return {}

    def save_domain_research(self, research_data: dict):
        """Save domain research results"""
        key = f"{self.session_prefix}domain:research"
        try:
            self.r.set(key, json.dumps(research_data))
            logger.info("Saved domain research")
        except Exception as e:
            logger.error(f"Failed to save domain research: {e}")

    def get_domain_research(self):
        """Get saved domain research"""
        key = f"{self.session_prefix}domain:research"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get domain research: {e}")
            return {}

    def save_domain_insights(self, insights_data: dict):
        """Save domain insights"""
        key = f"{self.session_prefix}domain:insights"
        try:
            self.r.set(key, json.dumps(insights_data))
            logger.info("Saved domain insights")
        except Exception as e:
            logger.error(f"Failed to save domain insights: {e}")

    def get_domain_insights(self):
        """Get saved domain insights"""
        key = f"{self.session_prefix}domain:insights"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get domain insights: {e}")
            return {}

    def save_domain_prompts(self, prompts_data: dict):
        """Save domain-specific prompts for agents"""
        key = f"{self.session_prefix}domain:prompts"
        try:
            self.r.set(key, json.dumps(prompts_data))
            logger.info("Saved domain-specific prompts")
        except Exception as e:
            logger.error(f"Failed to save domain prompts: {e}")

    def get_domain_prompts(self):
        """Get saved domain-specific prompts"""
        key = f"{self.session_prefix}domain:prompts"
        try:
            data = self.r.get(key)
            return json.loads(data) if data else {}
        except Exception as e:
            logger.error(f"Failed to get domain prompts: {e}")
            return {}

    def clear_session(self):
        """Clear all state for the current session (useful for restarts)"""
        keys = self.r.keys(f"{self.session_prefix}*")
        if keys:
            self.r.delete(*keys)
            logger.info(f"Cleared session state for {self.session_prefix}")
