"""
Session analyzer for extracting debugging patterns from Bob IDE sessions.

This module analyzes conversation messages to identify reasoning steps and
root causes in debugging sessions.
"""

import re
from src.models import SessionData, SessionMessage, ReasoningStep


# Pattern definitions for different debugging outcomes
DEAD_END_PATTERNS = [
    r"that didn't work",
    r"still failing",
    r"no change",
    r"same error",
    r"didn't help",
    r"not working",
    r"i thought.*might be",
    r"was actually about to",
]

INSIGHT_PATTERNS = [
    r"the issue is",
    r"i found",
    r"the problem is",
    r"this is caused by",
    r"missing await",
    r"race condition",
    r"root cause",
    r"the bug is",
]

CONFIRMED_FIX_PATTERNS = [
    r"that fixed it",
    r"working now",
    r"it works",
    r"resolved",
    r"fixed",
    r"solved",
    r"success",
]

PREVENTION_PATTERNS = [
    r"to prevent",
    r"add a lint rule",
    r"going forward",
    r"to avoid this",
    r"in the future",
    r"prevent similar",
]


def analyze_session(session: SessionData) -> tuple[list[ReasoningStep], str]:
    """
    Analyze a debugging session to extract reasoning steps and root cause.
    
    Scans through session messages looking for debugging patterns:
    - Dead-ends: User messages indicating failed attempts
    - Insights: Bob messages identifying problems
    - Confirmed fixes: User messages confirming solutions work
    - Prevention: Bob messages suggesting preventive measures
    
    Args:
        session: Parsed session data containing messages
        
    Returns:
        Tuple of (reasoning_steps, root_cause) where:
        - reasoning_steps: List of ReasoningStep objects in chronological order
        - root_cause: The longest insight message content (max 300 chars)
        
    Raises:
        ValueError: If no debugging patterns are found in the session
    """
    reasoning_steps: list[ReasoningStep] = []
    insight_messages: list[tuple[SessionMessage, int]] = []  # (message, index)
    step_number = 1
    
    for idx, message in enumerate(session.messages):
        outcome = _detect_outcome(message)
        
        if outcome:
            # Create reasoning step
            step = ReasoningStep(
                step_number=step_number,
                description=_extract_description(message.content),
                outcome=outcome,
                code_reference=None  # Could be enhanced to extract code refs
            )
            reasoning_steps.append(step)
            step_number += 1
            
            # Track insight messages for root cause extraction
            if outcome == "insight":
                insight_messages.append((message, idx))
    
    if not reasoning_steps:
        raise ValueError("Session contains no recognizable debugging patterns")
    
    # Extract root cause from the longest insight message
    root_cause = _extract_root_cause(insight_messages)
    
    return reasoning_steps, root_cause


def _detect_outcome(message: SessionMessage) -> str | None:
    """
    Detect the outcome type of a message based on pattern matching.
    
    Args:
        message: The message to analyze
        
    Returns:
        Outcome type ('dead-end', 'insight', 'confirmed-fix', 'prevention')
        or None if no pattern matches
    """
    content_lower = message.content.lower()
    
    # Check for dead-end patterns in user messages
    if message.role == "user":
        for pattern in DEAD_END_PATTERNS:
            if re.search(pattern, content_lower, re.IGNORECASE):
                return "dead-end"
        
        # Check for confirmed fix patterns in user messages
        for pattern in CONFIRMED_FIX_PATTERNS:
            if re.search(pattern, content_lower, re.IGNORECASE):
                return "confirmed-fix"
    
    # Check for insight and prevention patterns in Bob messages
    elif message.role == "assistant":
        for pattern in INSIGHT_PATTERNS:
            if re.search(pattern, content_lower, re.IGNORECASE):
                return "insight"
        
        for pattern in PREVENTION_PATTERNS:
            if re.search(pattern, content_lower, re.IGNORECASE):
                return "prevention"
    
    return None


def _extract_description(content: str) -> str:
    """
    Extract a concise description from message content.
    
    Takes the first sentence or first 150 characters, whichever is shorter.
    
    Args:
        content: Full message content
        
    Returns:
        Extracted description
    """
    # Remove code blocks for cleaner descriptions
    content_no_code = re.sub(r'```[\s\S]*?```', '[code block]', content)
    
    # Get first sentence or first 150 chars
    sentences = re.split(r'[.!?]\s+', content_no_code.strip())
    first_sentence = sentences[0] if sentences else content_no_code
    
    # Limit to 150 characters
    if len(first_sentence) > 150:
        return first_sentence[:147] + "..."
    
    return first_sentence


def _extract_root_cause(
    insight_messages: list[tuple[SessionMessage, int]]
) -> str:
    """
    Extract root cause from insight messages.
    
    Selects the longest insight message as it likely contains the most
    detailed explanation of the root cause.
    
    Args:
        insight_messages: List of (message, index) tuples for insight messages
        
    Returns:
        Root cause description (max 300 characters)
        
    Raises:
        ValueError: If no insight messages were found
    """
    if not insight_messages:
        raise ValueError("No insight messages found to extract root cause")
    
    # Find the longest insight message
    longest_message = max(insight_messages, key=lambda x: len(x[0].content))
    root_cause_content = longest_message[0].content
    
    # Trim to 300 characters
    if len(root_cause_content) > 300:
        return root_cause_content[:297] + "..."
    
    return root_cause_content

# Made with Bob
