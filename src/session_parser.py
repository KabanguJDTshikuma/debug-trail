"""
Parser for Bob IDE session export markdown files.

This module provides functionality to parse session exports into structured
SessionData objects for further processing.
"""

import re
from pathlib import Path
from src.models import SessionData, SessionMessage


def parse_session_file(path: Path) -> SessionData:
    """
    Parse a Bob IDE session export markdown file into a SessionData object.
    
    The expected format:
    - Header section with bold markdown fields (Task ID, Title, Tokens Used, Duration)
    - Separator line (---)
    - Message blocks starting with ## Message N, followed by Role and Timestamp fields
    
    Args:
        path: Path to the session markdown file
        
    Returns:
        SessionData object containing parsed session information
        
    Raises:
        ValueError: If required header fields are missing or no messages found
        FileNotFoundError: If the file does not exist
    """
    if not path.exists():
        raise FileNotFoundError(f"Session file not found: {path}")
    
    content = path.read_text(encoding='utf-8')
    
    # Parse header section
    task_id = _extract_header_field(content, 'Task ID')
    task_title = _extract_header_field(content, 'Title')
    tokens_used = _extract_header_int(content, 'Tokens Used')
    duration_ms = _extract_header_duration(content, 'Duration')
    
    # Parse message blocks
    messages = _parse_messages(content)
    
    if not messages:
        raise ValueError("No messages found in session file")
    
    return SessionData(
        task_id=task_id,
        task_title=task_title,
        messages=messages,
        tokens_used=tokens_used,
        duration_ms=duration_ms
    )


def _extract_header_field(content: str, field_name: str) -> str:
    """
    Extract a string field from the markdown header.
    
    Args:
        content: Full file content
        field_name: Name of the field to extract (e.g., 'Task ID', 'Title')
        
    Returns:
        Extracted field value
        
    Raises:
        ValueError: If field is not found
    """
    # Match bold markdown field: **Field Name:** value
    pattern = rf'\*\*{re.escape(field_name)}:\*\*\s+(.+?)(?:\s*\n|$)'
    match = re.search(pattern, content)
    
    if not match:
        raise ValueError(f"Required header field '{field_name}' not found")
    
    value = match.group(1).strip()
    if not value:
        raise ValueError(f"Header field '{field_name}' is empty")
    
    return value


def _extract_header_int(content: str, field_name: str) -> int:
    """
    Extract an integer field from the markdown header.
    
    Args:
        content: Full file content
        field_name: Name of the field to extract
        
    Returns:
        Extracted integer value
        
    Raises:
        ValueError: If field is not found or cannot be converted to int
    """
    value_str = _extract_header_field(content, field_name)
    
    try:
        return int(value_str)
    except ValueError:
        raise ValueError(f"Header field '{field_name}' must be an integer, got: {value_str}")


def _extract_header_duration(content: str, field_name: str) -> int:
    """
    Extract duration in milliseconds from the header.
    
    Handles formats like "7234000ms" and extracts the numeric value.
    
    Args:
        content: Full file content
        field_name: Name of the duration field
        
    Returns:
        Duration in milliseconds as integer
        
    Raises:
        ValueError: If field is not found or format is invalid
    """
    value_str = _extract_header_field(content, field_name)
    
    # Remove 'ms' suffix if present
    duration_match = re.match(r'(\d+)(?:ms)?$', value_str)
    if not duration_match:
        raise ValueError(f"Invalid duration format in '{field_name}': {value_str}")
    
    try:
        return int(duration_match.group(1))
    except ValueError:
        raise ValueError(f"Could not parse duration from '{field_name}': {value_str}")


def _parse_messages(content: str) -> list[SessionMessage]:
    """
    Parse all message blocks from the session content.
    
    Message blocks start with ## Message N and contain Role and Timestamp fields,
    followed by the message content until the next message block or end of file.
    
    Args:
        content: Full file content
        
    Returns:
        List of SessionMessage objects in chronological order
    """
    messages = []
    
    # Split content into message blocks using ## Message N as delimiter
    message_pattern = r'##\s+Message\s+\d+\s*\n'
    blocks = re.split(message_pattern, content)
    
    # First block is the header, skip it
    for block in blocks[1:]:
        if not block.strip():
            continue
        
        message = _parse_message_block(block)
        if message:
            messages.append(message)
    
    return messages


def _parse_message_block(block: str) -> SessionMessage | None:
    """
    Parse a single message block into a SessionMessage.
    
    Expected format:
    **Role:** user|assistant
    **Timestamp:** ISO8601 timestamp
    
    Message content...
    
    Args:
        block: Content of a single message block
        
    Returns:
        SessionMessage object or None if block is invalid
    """
    # Extract role
    role_match = re.search(r'\*\*Role:\*\*\s+(user|assistant)', block, re.IGNORECASE)
    if not role_match:
        return None
    
    role = role_match.group(1).lower()
    if role not in ('user', 'assistant'):
        return None
    
    # Extract timestamp (optional)
    timestamp_match = re.search(r'\*\*Timestamp:\*\*\s+(.+?)(?:\n|$)', block)
    timestamp = timestamp_match.group(1).strip() if timestamp_match else None
    
    # Extract content (everything after the metadata fields until separator or end)
    # Remove the Role and Timestamp lines, then take content until --- or end
    content_start = block.find('\n', max(
        role_match.end(),
        timestamp_match.end() if timestamp_match else 0
    ))
    
    if content_start == -1:
        return None
    
    content = block[content_start:].strip()
    
    # Remove trailing separator if present
    content = re.sub(r'\n---\s*$', '', content).strip()
    
    if not content:
        return None
    
    return SessionMessage(
        role=role,  # type: ignore
        content=content,
        timestamp=timestamp
    )

# Made with Bob
