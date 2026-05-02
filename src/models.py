"""
Pydantic v2 models for Debug Trail.

This module defines all data models used throughout the application for
parsing Bob IDE sessions and generating post-mortems.
"""

from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class SessionMessage(BaseModel):
    """
    A single message in a Bob IDE session.
    
    Represents one turn in the conversation between user and assistant,
    capturing the role, content, and optional timestamp.
    """
    
    role: Literal['user', 'assistant'] = Field(
        ...,
        description="The role of the message sender"
    )
    content: str = Field(
        ...,
        min_length=1,
        description="The message content"
    )
    timestamp: str | None = Field(
        default=None,
        description="ISO 8601 timestamp of when the message was sent"
    )


class SessionData(BaseModel):
    """
    Complete data from a Bob IDE session export.
    
    Contains all messages exchanged during a debugging session along with
    metadata about resource usage and duration.
    """
    
    task_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier for the debugging task"
    )
    task_title: str = Field(
        ...,
        min_length=1,
        description="Human-readable title of the debugging task"
    )
    messages: list[SessionMessage] = Field(
        ...,
        min_length=1,
        description="Chronological list of messages in the session"
    )
    tokens_used: int = Field(
        ...,
        ge=0,
        description="Total tokens consumed during the session"
    )
    duration_ms: int = Field(
        ...,
        ge=0,
        description="Session duration in milliseconds"
    )


class ReasoningStep(BaseModel):
    """
    A single step in the debugging reasoning trail.
    
    Captures one discrete reasoning action taken during debugging, including
    its outcome and any relevant code references.
    """
    
    step_number: int = Field(
        ...,
        ge=1,
        description="Sequential number of this reasoning step"
    )
    description: str = Field(
        ...,
        min_length=1,
        description="Description of what was attempted or discovered"
    )
    outcome: Literal['dead-end', 'insight', 'confirmed-fix', 'prevention'] = Field(
        ...,
        description="The result of this reasoning step"
    )
    code_reference: str | None = Field(
        default=None,
        description="Optional reference to relevant code (file path, line number, etc.)"
    )


class PostMortem(BaseModel):
    """
    Immutable post-mortem analysis of a debugging session.
    
    Synthesizes the debugging session into a structured report including
    root cause, reasoning trail, and prevention strategies. Once created,
    this model cannot be modified.
    """
    
    model_config = ConfigDict(frozen=True)
    
    issue_title: str = Field(
        ...,
        min_length=1,
        description="Concise title describing the issue that was debugged"
    )
    root_cause: str = Field(
        ...,
        min_length=1,
        description="Explanation of the underlying cause of the issue"
    )
    reasoning_trail: list[ReasoningStep] = Field(
        ...,
        min_length=1,
        description="Chronological steps taken during debugging"
    )
    prevention: str = Field(
        ...,
        min_length=1,
        description="Recommendations to prevent similar issues in the future"
    )
    tags: list[str] = Field(
        ...,
        min_length=1,
        description="Categorization tags for the post-mortem"
    )
    session_duration_ms: int = Field(
        ...,
        ge=0,
        description="Duration of the original debugging session in milliseconds"
    )
    audience: Literal['developer', 'product-owner'] = Field(
        default='developer',
        description="Target audience for the post-mortem report"
    )


__all__ = [
    'SessionMessage',
    'SessionData',
    'ReasoningStep',
    'PostMortem',
]

# Made with Bob
