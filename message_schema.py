from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional, Dict, Any
from uuid import uuid4
from datetime import datetime

class MessageType(str, Enum):
    TASK = "task"
    RESULT = "result"
    REVISION_REQUEST = "revision_request"
    CONFIRMATION = "confirmation"
    ERROR = "error"

class AgentMessage(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid4()))
    from_agent: str
    to_agent: str
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    parent_message_id: Optional[str] = None

    def to_json(self):
        return self.model_dump_json()

    @classmethod
    def from_json(cls, json_str: str):
        return cls.model_validate_json(json_str)
