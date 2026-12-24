from typing import Annotated, Literal, Any
from pydantic import BaseModel, ConfigDict

from typing import Annotated, Literal
from pydantic import BaseModel, Field

class TextEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["text"] = "text"
    content: str

class ReasoningEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["reasoning"] = "reasoning"
    content: str

class ToolCallStartEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["tool_call_start"] = "tool_call_start"
    tool_name: str

class ToolCallEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["tool_call"] = "tool_call"
    tool_name: str
    tool_args: dict[str, Any]
    tool_call_id: str

class ToolResultEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["tool_result"] = "tool_result"
    tool_name: str
    tool_args: dict[str, Any] | None
    tool_call_id: str
    tool_result: list[dict[str, Any]]

class GuardRejectionEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal["guard_rejection"] = "guard_rejection"
    content: list[dict[str, Any]]

AgentEvent = Annotated[
    TextEvent | ReasoningEvent | ToolCallEvent | ToolResultEvent| GuardRejectionEvent,
    Field(discriminator="event_type"),
]