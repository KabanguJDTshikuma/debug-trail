"""
Tests for session parser functionality.
"""

from pathlib import Path
import pytest
from src.session_parser import parse_session_file
from src.models import SessionData


def test_extracts_task_id(parsed_session: SessionData):
    """Verify that task_id is extracted as a non-empty string."""
    assert isinstance(parsed_session.task_id, str)
    assert len(parsed_session.task_id) > 0
    assert parsed_session.task_id == "task_20260502_django_payment_timeout"


def test_extracts_title(parsed_session: SessionData):
    """Verify that task_title is extracted as a non-empty string."""
    assert isinstance(parsed_session.task_title, str)
    assert len(parsed_session.task_title) > 0
    assert "payment" in parsed_session.task_title.lower()


def test_message_count(parsed_session: SessionData):
    """Verify that at least 8 messages are parsed from the session."""
    assert len(parsed_session.messages) >= 8
    # The sample session should have 16 messages
    assert len(parsed_session.messages) == 16


def test_first_message_is_user(parsed_session: SessionData):
    """Verify that the first message in the session is from the user."""
    assert len(parsed_session.messages) > 0
    assert parsed_session.messages[0].role == "user"


def test_tokens_used_positive(parsed_session: SessionData):
    """Verify that tokens_used is a positive integer."""
    assert isinstance(parsed_session.tokens_used, int)
    assert parsed_session.tokens_used > 0
    assert parsed_session.tokens_used == 8742


def test_duration_ms_positive(parsed_session: SessionData):
    """Verify that duration_ms is a positive integer."""
    assert isinstance(parsed_session.duration_ms, int)
    assert parsed_session.duration_ms > 0
    assert parsed_session.duration_ms == 7234000


def test_messages_have_content(parsed_session: SessionData):
    """Verify that all messages have non-empty content."""
    for message in parsed_session.messages:
        assert isinstance(message.content, str)
        assert len(message.content) > 0


def test_messages_have_valid_roles(parsed_session: SessionData):
    """Verify that all messages have valid roles (user or assistant)."""
    for message in parsed_session.messages:
        assert message.role in ("user", "assistant")


def test_invalid_file_raises_value_error(tmp_path: Path):
    """Verify that a malformed markdown file raises ValueError with useful message."""
    malformed_file = tmp_path / "malformed.md"
    malformed_file.write_text("""
# Bob IDE Session Export

This file is missing the required header fields.

## Message 1
**Role:** user

Some content here.
""")
    
    with pytest.raises(ValueError) as exc_info:
        parse_session_file(malformed_file)
    
    # Verify the error message is descriptive
    error_message = str(exc_info.value)
    assert "Task ID" in error_message or "Title" in error_message or "Tokens Used" in error_message


def test_missing_header_field(tmp_path: Path):
    """Verify that a file missing the Task ID field raises ValueError."""
    missing_task_id_file = tmp_path / "missing_task_id.md"
    missing_task_id_file.write_text("""
# Bob IDE Session Export

**Title:** Some debugging task
**Tokens Used:** 1000
**Duration:** 5000ms

---

## Message 1
**Role:** user
**Timestamp:** 2026-05-02T18:15:23Z

Test message content.
""")
    
    with pytest.raises(ValueError) as exc_info:
        parse_session_file(missing_task_id_file)
    
    error_message = str(exc_info.value)
    assert "Task ID" in error_message
    assert "not found" in error_message.lower()


def test_missing_messages_raises_value_error(tmp_path: Path):
    """Verify that a file with no messages raises ValueError."""
    no_messages_file = tmp_path / "no_messages.md"
    no_messages_file.write_text("""
# Bob IDE Session Export

**Task ID:** test_task_123
**Title:** Test task
**Tokens Used:** 100
**Duration:** 1000ms

---

This file has no message blocks.
""")
    
    with pytest.raises(ValueError) as exc_info:
        parse_session_file(no_messages_file)
    
    error_message = str(exc_info.value)
    assert "no messages" in error_message.lower()


def test_file_not_found_raises_error(tmp_path: Path):
    """Verify that a non-existent file raises FileNotFoundError."""
    non_existent = tmp_path / "does_not_exist.md"
    
    with pytest.raises(FileNotFoundError) as exc_info:
        parse_session_file(non_existent)
    
    error_message = str(exc_info.value)
    assert "not found" in error_message.lower()


def test_invalid_duration_format(tmp_path: Path):
    """Verify that invalid duration format raises ValueError."""
    invalid_duration_file = tmp_path / "invalid_duration.md"
    invalid_duration_file.write_text("""
# Bob IDE Session Export

**Task ID:** test_task_123
**Title:** Test task
**Tokens Used:** 100
**Duration:** invalid_duration

---

## Message 1
**Role:** user
**Timestamp:** 2026-05-02T18:15:23Z

Test content.
""")
    
    with pytest.raises(ValueError) as exc_info:
        parse_session_file(invalid_duration_file)
    
    error_message = str(exc_info.value)
    assert "duration" in error_message.lower()


def test_invalid_tokens_format(tmp_path: Path):
    """Verify that non-integer tokens value raises ValueError."""
    invalid_tokens_file = tmp_path / "invalid_tokens.md"
    invalid_tokens_file.write_text("""
# Bob IDE Session Export

**Task ID:** test_task_123
**Title:** Test task
**Tokens Used:** not_a_number
**Duration:** 1000ms

---

## Message 1
**Role:** user
**Timestamp:** 2026-05-02T18:15:23Z

Test content.
""")
    
    with pytest.raises(ValueError) as exc_info:
        parse_session_file(invalid_tokens_file)
    
    error_message = str(exc_info.value)
    assert "tokens used" in error_message.lower() or "integer" in error_message.lower()

# Made with Bob
