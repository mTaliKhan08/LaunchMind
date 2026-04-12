import json
import logging
import os
import time

import redis

from config import Config
from message_schema import AgentMessage

# Configure logging
logging.basicConfig(level=Config.LOG_LEVEL)
logger = logging.getLogger(__name__)


class MessageBus:
    def __init__(self, host=Config.REDIS_HOST, port=Config.REDIS_PORT):
        self.host = host
        self.port = port
        self.session_name = "default_session"
        self.log_file = "message_log_default.json"
        self.session_dir = os.path.join("logs", self.session_name)
        self.inbox_dir = os.path.join(self.session_dir, "inbox")
        self.offset_dir = os.path.join(self.session_dir, "offsets")
        self.r = None
        self.use_redis = False

        try:
            self.r = redis.Redis(host=host, port=port, decode_responses=True)
            self.r.ping()
            self.use_redis = True
        except Exception as e:
            self.r = None
            logger.warning(
                "Redis unavailable at %s:%s, using file-backed message bus: %s",
                host,
                port,
                e,
            )

    def set_session_name(self, name: str):
        """Update the session name and create a new log file."""
        safe_name = "".join([c if c.isalnum() else "_" for c in name])
        self.session_name = safe_name
        self.log_file = f"logs/{self.session_name}.json"
        self.session_dir = os.path.join("logs", self.session_name)
        self.inbox_dir = os.path.join(self.session_dir, "inbox")
        self.offset_dir = os.path.join(self.session_dir, "offsets")

        os.makedirs("logs", exist_ok=True)
        os.makedirs(self.session_dir, exist_ok=True)
        os.makedirs(self.inbox_dir, exist_ok=True)
        os.makedirs(self.offset_dir, exist_ok=True)

        if not os.path.exists(self.log_file):
            with open(self.log_file, "w", encoding="utf-8") as f:
                json.dump([], f)

        logger.info(f"Session started: {self.session_name}. Logging to {self.log_file}")

    def publish_message(self, message: AgentMessage):
        """Publishes a message to a specific agent's stream or file inbox."""
        stream_key = f"stream:agent:{message.to_agent}"
        
        # Debug logging
        logger.debug(f"[TRACE] Message Queue: {message.from_agent} -> {message.to_agent} | "
                    f"Type: {message.message_type.name} | Payload keys: {list(message.payload.keys())}")

        if self.use_redis and self.r is not None:
            try:
                self.r.xadd(stream_key, {"data": message.to_json()})
                self._log_to_file(message)
                logger.debug(f"[REDIS] Published message {message.message_id[:8]}... to {stream_key}")
                return
            except Exception as e:
                logger.warning(
                    "Redis publish failed for %s, switching to file-backed inboxes: %s",
                    stream_key,
                    e,
                )
                self.use_redis = False
                self.r = None

        self._append_to_inbox(message)
        self._log_to_file(message)
        logger.debug(f"[FILE] Published message {message.message_id[:8]}... to inbox for {message.to_agent}")

    def listen_for_agent(self, agent_name: str):
        """Listen to an agent's stream and yields incoming messages."""
        if self.use_redis and self.r is not None:
            yield from self._listen_with_redis(agent_name)
            return

        yield from self._listen_with_file_inbox(agent_name)

    def _listen_with_redis(self, agent_name: str):
        stream_key = f"stream:agent:{agent_name}"
        last_id = "$"

        logger.info(f"Listening on stream: {stream_key}")

        while True:
            try:
                streams = self.r.xread({stream_key: last_id}, block=1000)
            except Exception as e:
                logger.warning(
                    "Redis listen failed for %s, switching to file-backed inboxes: %s",
                    stream_key,
                    e,
                )
                self.use_redis = False
                self.r = None
                yield from self._listen_with_file_inbox(agent_name)
                return

            if streams:
                for _stream, messages in streams:
                    for msg_id, data in messages:
                        last_id = msg_id
                        msg = AgentMessage.from_json(data["data"])
                        logger.debug(f"[TRACE] Agent {agent_name} received: {msg.from_agent} -> {agent_name} | "
                                   f"Type: {msg.message_type.name} (msg_id: {msg.message_id[:8]}...)")
                        yield msg

    def _listen_with_file_inbox(self, agent_name: str):
        inbox_file = os.path.join(self.inbox_dir, f"{agent_name}.jsonl")
        offset_file = os.path.join(self.offset_dir, f"{agent_name}.offset")
        logger.info(f"Listening on inbox file: {inbox_file}")

        last_position = 0
        if os.path.exists(offset_file):
            try:
                with open(offset_file, "r", encoding="utf-8") as f:
                    offset_text = f.read().strip()
                    last_position = int(offset_text) if offset_text else 0
            except Exception:
                last_position = 0

        while True:
            if os.path.exists(inbox_file):
                try:
                    with open(inbox_file, "r", encoding="utf-8") as f:
                        f.seek(last_position)
                        while True:
                            line = f.readline()
                            if not line:
                                break

                            last_position = f.tell()
                            with open(offset_file, "w", encoding="utf-8") as offset_handle:
                                offset_handle.write(str(last_position))

                            line = line.strip()
                            if not line:
                                continue

                            msg = AgentMessage.from_json(line)
                            logger.debug(f"[TRACE] Agent {agent_name} received from file: {msg.from_agent} -> {agent_name} | "
                                       f"Type: {msg.message_type.name} (msg_id: {msg.message_id[:8]}...)")
                            yield msg
                except Exception as e:
                    logger.error(f"Failed to read inbox for {agent_name}: {e}")

            time.sleep(1)

    def _append_to_inbox(self, message: AgentMessage):
        """Append a message to the target agent's file-backed inbox."""
        os.makedirs(self.inbox_dir, exist_ok=True)
        inbox_file = os.path.join(self.inbox_dir, f"{message.to_agent}.jsonl")
        try:
            with open(inbox_file, "a", encoding="utf-8") as f:
                f.write(message.to_json() + "\n")
        except Exception as e:
            logger.error(f"Failed to append message to inbox for {message.to_agent}: {e}")

    def _log_to_file(self, message: AgentMessage):
        """Append a message to the session-specific JSON log file."""
        try:
            if not os.path.exists(self.log_file):
                self.set_session_name(self.session_name)

            log_data = []
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    log_data = json.load(f)
            except json.JSONDecodeError:
                log_data = []

            log_data.append(message.model_dump())

            with open(self.log_file, "w", encoding="utf-8") as f:
                json.dump(log_data, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to log message to file: {e}")

    def get_full_history(self):
        """Retrieve full message history from the current session log file."""
        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read message log: {e}")
            return []
