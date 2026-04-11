from abc import ABC, abstractmethod
import logging
from message_bus import MessageBus
from llm_client import LLMClient
from message_schema import AgentMessage, MessageType
from utils import retry

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    def __init__(self, name: str, llm_client: LLMClient, message_bus: MessageBus):
        self.name = name.lower()
        self.llm = llm_client
        self.bus = message_bus
        logger.info(f"Initialized agent: {self.name}")

    def send_message(self, to_agent: str, message_type: MessageType, 
                     payload: dict, parent_id: str = None):
        """Creates and publishes a message to the bus"""
        message = AgentMessage(
            from_agent=self.name,
            to_agent=to_agent,
            message_type=message_type,
            payload=payload,
            parent_message_id=parent_id
        )
        self.bus.publish_message(message)

    def log(self, level, message):
        """Standardized logging for agents"""
        if level == "info":
            logger.info(f"[{self.name}] {message}")
        elif level == "error":
            logger.error(f"[{self.name}] {message}")
        elif level == "warning":
            logger.warning(f"[{self.name}] {message}")

    @abstractmethod
    def listen_and_act(self):
        """Listen to incoming messages and call execute()"""
        pass

    @abstractmethod
    def execute(self, message: AgentMessage):
        """Specific logic for each agent. Must be implemented by subclass."""
        pass
