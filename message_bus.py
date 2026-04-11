import redis
import json
import logging
import os
from datetime import datetime
from config import Config
from message_schema import AgentMessage

# Configure logging
logging.basicConfig(level=Config.LOG_LEVEL)
logger = logging.getLogger(__name__)

class MessageBus:
    def __init__(self, host=Config.REDIS_HOST, port=Config.REDIS_PORT):
        self.r = redis.Redis(host=host, port=port, decode_responses=True)
        self.session_name = "default_session"
        self.log_file = "message_log_default.json"
        
    def set_session_name(self, name: str):
        """Update the session name and create a new log file"""
        safe_name = "".join([c if c.isalnum() else "_" for c in name])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_name = f"{safe_name}_{timestamp}"
        self.log_file = f"logs/{self.session_name}.json"
        
        # Ensure logs directory exists
        os.makedirs("logs", exist_ok=True)
        
        # Initialize log file
        with open(self.log_file, "w") as f:
            json.dump([], f)
        logger.info(f"Session started: {self.session_name}. Logging to {self.log_file}")

    def publish_message(self, message: AgentMessage):
        """Publishes a message to a specific agent's stream"""
        stream_key = f"stream:agent:{message.to_agent}"
        msg_dict = message.model_dump()
        # Redis streams require strings or bytes; we store the JSON string of the whole message
        self.r.xadd(stream_key, {"data": message.to_json()})
        
        self._log_to_file(message)
        logger.info(f"Published message {message.message_id} to stream {stream_key}")

    def listen_for_agent(self, agent_name: str):
        """Listen to an agent's stream and yields incoming messages"""
        stream_key = f"stream:agent:{agent_name}"
        # Start reading from the end of the stream for new messages
        # In a real production system, we'd use consumer groups (XREADGROUP) for persistence
        last_id = "$" 
        
        logger.info(f"Listening on stream: {stream_key}")
        
        while True:
            # Block for 1 second waiting for new messages
            streams = self.r.xread({stream_key: last_id}, block=1000)
            if streams:
                for stream, messages in streams:
                    for msg_id, data in messages:
                        last_id = msg_id
                        yield AgentMessage.from_json(data['data'])

    def _log_to_file(self, message: AgentMessage):
        """Append a message to the session-specific JSON log file"""
        try:
            if not os.path.exists(self.log_file):
                self.set_session_name(self.session_name)
                
            with open(self.log_file, "r+") as f:
                log_data = json.load(f)
                log_data.append(message.model_dump())
                f.seek(0)
                json.dump(log_data, f, indent=4)
                f.truncate()
        except Exception as e:
            logger.error(f"Failed to log message to file: {e}")

    def get_full_history(self):
        """Retrieve full message history from the current session log file"""
        try:
            with open(self.log_file, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read message log: {e}")
            return []
