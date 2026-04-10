import redis
import json
import logging
from datetime import datetime
from config import Config
from message_schema import AgentMessage

# Configure logging
logging.basicConfig(level=Config.LOG_LEVEL)
logger = logging.getLogger(__name__)

class MessageBus:
    def __init__(self, host=Config.REDIS_HOST, port=Config.REDIS_PORT):
        self.r = redis.Redis(host=host, port=port, decode_responses=True)
        self.log_file = "message_log.json"
        
        # Initialize log file if it doesn't exist
        try:
            with open(self.log_file, "r") as f:
                pass
        except FileNotFoundError:
            with open(self.log_file, "w") as f:
                json.dump([], f)

    def publish_message(self, message: AgentMessage):
        """Publishes a message to a specific agent's channel"""
        channel = f"agent:{message.to_agent}"
        msg_json = message.to_json()
        
        self.r.publish(channel, msg_json)
        self._log_to_file(message)
        logger.info(f"Published message {message.message_id} from {message.from_agent} to {message.to_agent}")

    def listen_for_agent(self, agent_name: str):
        """Subscribe to an agent's channel and yields incoming messages"""
        pubsub = self.r.pubsub()
        channel = f"agent:{agent_name}"
        pubsub.subscribe(channel)
        
        logger.info(f"Subscribed to channel: {channel}")
        
        for message in pubsub.listen():
            if message['type'] == 'message':
                data = message['data']
                yield AgentMessage.from_json(data)

    def _log_to_file(self, message: AgentMessage):
        """Append a message to the local JSON log file for traceability"""
        try:
            with open(self.log_file, "r+") as f:
                log_data = json.load(f)
                log_data.append(message.model_dump())
                f.seek(0)
                json.dump(log_data, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to log message to file: {e}")

    def get_full_history(self):
        """Retrieve full message history from the log file"""
        try:
            with open(self.log_file, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read message log: {e}")
            return []
