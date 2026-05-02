"""
Tests for session analyzer functionality.
"""

import pytest
from src.session_analyzer import analyze_session
from src.models import SessionData, SessionMessage


def test_returns_reasoning_steps(parsed_session: SessionData):
    """Verify that analyze_session returns at least 2 reasoning steps."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert len(steps) >= 2
    assert isinstance(steps, list)


def test_has_at_least_one_insight(parsed_session: SessionData):
    """Verify that at least one reasoning step is an insight."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert any(s.outcome == 'insight' for s in steps), \
        "Expected at least one insight in reasoning steps"


def test_has_confirmed_fix(parsed_session: SessionData):
    """Verify that at least one reasoning step is a confirmed fix."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert any(s.outcome == 'confirmed-fix' for s in steps), \
        "Expected at least one confirmed fix in reasoning steps"


def test_root_cause_nonempty(parsed_session: SessionData):
    """Verify that root cause is a substantial non-empty string."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert isinstance(root_cause, str)
    assert len(root_cause) > 20, \
        f"Root cause too short: {len(root_cause)} chars"


def test_step_numbers_sequential(parsed_session: SessionData):
    """Verify that step numbers are sequential starting from 1."""
    steps, root_cause = analyze_session(parsed_session)
    
    step_numbers = [s.step_number for s in steps]
    expected_numbers = list(range(1, len(steps) + 1))
    
    assert step_numbers == expected_numbers, \
        f"Step numbers not sequential: {step_numbers}"


def test_empty_session_raises():
    """Verify that a session with no debugging patterns raises ValueError."""
    # Create a minimal session with one trivial message
    trivial_session = SessionData(
        task_id="test_123",
        task_title="Test task",
        messages=[
            SessionMessage(
                role="user",
                content="Hello, how are you?",
                timestamp=None
            )
        ],
        tokens_used=10,
        duration_ms=1000
    )
    
    with pytest.raises(ValueError) as exc_info:
        analyze_session(trivial_session)
    
    error_message = str(exc_info.value)
    assert "no recognizable debugging patterns" in error_message.lower()


def test_all_steps_have_descriptions(parsed_session: SessionData):
    """Verify that all reasoning steps have non-empty descriptions."""
    steps, root_cause = analyze_session(parsed_session)
    
    for step in steps:
        assert isinstance(step.description, str)
        assert len(step.description) > 0, \
            f"Step {step.step_number} has empty description"


def test_root_cause_max_length(parsed_session: SessionData):
    """Verify that root cause respects the 300 character limit."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert len(root_cause) <= 300, \
        f"Root cause exceeds 300 chars: {len(root_cause)}"


def test_has_dead_end_or_insight(parsed_session: SessionData):
    """Verify that the session contains dead-end or insight steps."""
    steps, root_cause = analyze_session(parsed_session)
    
    # The sample session should have either dead-ends or insights
    outcomes = {s.outcome for s in steps}
    assert 'dead-end' in outcomes or 'insight' in outcomes, \
        f"Expected dead-end or insight in outcomes, got: {outcomes}"


def test_has_prevention(parsed_session: SessionData):
    """Verify that the session contains at least one prevention step."""
    steps, root_cause = analyze_session(parsed_session)
    
    assert any(s.outcome == 'prevention' for s in steps), \
        "Expected at least one prevention step in reasoning steps"


def test_step_outcomes_are_valid(parsed_session: SessionData):
    """Verify that all step outcomes are valid literals."""
    steps, root_cause = analyze_session(parsed_session)
    
    valid_outcomes = {'dead-end', 'insight', 'confirmed-fix', 'prevention'}
    
    for step in steps:
        assert step.outcome in valid_outcomes, \
            f"Invalid outcome '{step.outcome}' in step {step.step_number}"


def test_session_with_only_user_messages_raises():
    """Verify that a session with only user messages raises ValueError."""
    user_only_session = SessionData(
        task_id="test_456",
        task_title="User only test",
        messages=[
            SessionMessage(role="user", content="I have a problem", timestamp=None),
            SessionMessage(role="user", content="Still not working", timestamp=None),
            SessionMessage(role="user", content="Any ideas?", timestamp=None),
        ],
        tokens_used=50,
        duration_ms=2000
    )
    
    with pytest.raises(ValueError) as exc_info:
        analyze_session(user_only_session)
    
    error_message = str(exc_info.value)
    # Could be either "no recognizable debugging patterns" or "no insight messages"
    assert ("no recognizable debugging patterns" in error_message.lower() or
            "no insight messages" in error_message.lower())


def test_session_with_only_assistant_messages_raises():
    """Verify that a session with only assistant messages raises ValueError."""
    assistant_only_session = SessionData(
        task_id="test_789",
        task_title="Assistant only test",
        messages=[
            SessionMessage(role="assistant", content="Let me help you", timestamp=None),
            SessionMessage(role="assistant", content="Here's some info", timestamp=None),
        ],
        tokens_used=30,
        duration_ms=1500
    )
    
    with pytest.raises(ValueError) as exc_info:
        analyze_session(assistant_only_session)
    
    error_message = str(exc_info.value)
    assert "no recognizable debugging patterns" in error_message.lower()

# Made with Bob
