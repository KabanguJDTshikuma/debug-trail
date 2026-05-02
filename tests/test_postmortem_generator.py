"""
Tests for post-mortem generator functionality.
"""

import pytest
import respx
import httpx
from src.postmortem_generator import generate_postmortem
from src.models import SessionData, SessionMessage, ReasoningStep, PostMortem


@pytest.fixture
def sample_session() -> SessionData:
    """Create a sample session for testing."""
    return SessionData(
        task_id="test_task_123",
        task_title="Debug payment timeout issue",
        messages=[
            SessionMessage(role="user", content="I have a timeout error", timestamp=None),
            SessionMessage(role="assistant", content="The issue is missing await", timestamp=None),
        ],
        tokens_used=500,
        duration_ms=120000
    )


@pytest.fixture
def sample_steps() -> list[ReasoningStep]:
    """Create sample reasoning steps."""
    return [
        ReasoningStep(
            step_number=1,
            description="User reported timeout error",
            outcome="dead-end",
            code_reference=None
        ),
        ReasoningStep(
            step_number=2,
            description="Identified missing await in async code",
            outcome="insight",
            code_reference=None
        ),
        ReasoningStep(
            step_number=3,
            description="Fix confirmed working",
            outcome="confirmed-fix",
            code_reference=None
        ),
    ]


@pytest.fixture
def sample_postmortem(sample_steps: list[ReasoningStep]) -> PostMortem:
    """Create a realistic PostMortem object for testing."""
    return PostMortem(
        issue_title="Payment Processing Timeout Due to Missing Await",
        root_cause="The payment processing function was called without await in an async view, causing blocking I/O.",
        reasoning_trail=sample_steps,
        prevention="Add async/await linting rules and code review checklist for async boundaries.",
        tags=["async", "payment", "timeout", "python"],
        session_duration_ms=120000,
        audience="developer"
    )


@pytest.mark.asyncio
@respx.mock
async def test_calls_iam_token_endpoint(sample_session, sample_steps, monkeypatch):
    """Verify that the IAM token endpoint is called with correct grant_type."""
    # Set environment variables
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token endpoint
    iam_route = respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai endpoint
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{
                "message": {
                    "content": '{"issue_title":"Test","root_cause":"Test cause","prevention":"Test prevention","tags":["test"]}'
                }
            }]
        })
    )
    
    await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    # Verify IAM call was made
    assert iam_route.called
    # Verify grant_type in request body
    request = iam_route.calls[0].request
    assert b"grant_type=urn:ibm:params:oauth:grant-type:apikey" in request.content


@pytest.mark.asyncio
@respx.mock
async def test_calls_granite_endpoint(sample_session, sample_steps, monkeypatch):
    """Verify that the watsonx.ai chat endpoint is called with granite model."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai endpoint
    granite_route = respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{
                "message": {
                    "content": '{"issue_title":"Test","root_cause":"Test cause","prevention":"Test prevention","tags":["test"]}'
                }
            }]
        })
    )
    
    await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    # Verify Granite call was made
    assert granite_route.called
    import json
    request_json = json.loads(granite_route.calls[0].request.content)
    assert "granite" in request_json["model_id"].lower()


@pytest.mark.asyncio
@respx.mock
async def test_parses_valid_json_response(sample_session, sample_steps, monkeypatch):
    """Verify that a valid JSON response from Granite is parsed correctly."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with valid JSON
    valid_json = '{"issue_title":"Payment Timeout","root_cause":"Missing await in async code","prevention":"Add linting rules","tags":["async","payment","bug"]}'
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content": valid_json}}]
        })
    )
    
    result = await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    # Verify all required fields are present
    assert isinstance(result, PostMortem)
    assert result.issue_title == "Payment Timeout"
    assert result.root_cause == "Missing await in async code"
    assert result.prevention == "Add linting rules"
    assert result.tags == ["async", "payment", "bug"]
    assert result.reasoning_trail == sample_steps
    assert result.session_duration_ms == 120000


@pytest.mark.asyncio
@respx.mock
async def test_handles_markdown_wrapped_json(sample_session, sample_steps, monkeypatch):
    """Verify that JSON wrapped in markdown fences is parsed correctly."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with markdown-wrapped JSON
    markdown_json = '```json\n{"issue_title":"Test Issue","root_cause":"Test cause","prevention":"Test prevention","tags":["test","markdown"]}\n```'
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content": markdown_json}}]
        })
    )
    
    result = await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    # Verify parsing succeeded
    assert isinstance(result, PostMortem)
    assert result.issue_title == "Test Issue"
    assert result.tags == ["test", "markdown"]


@pytest.mark.asyncio
@respx.mock
async def test_granite_500_retries(sample_session, sample_steps, monkeypatch):
    """Verify that a 500 error is retried and succeeds on second attempt."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with 500 then 200
    valid_json = '{"issue_title":"Test","root_cause":"Test cause","prevention":"Test prevention","tags":["test"]}'
    granite_route = respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        side_effect=[
            httpx.Response(500, text="Internal Server Error"),
            httpx.Response(200, json={
                "choices": [{"message": {"content": valid_json}}]
            })
        ]
    )
    
    result = await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    # Verify retry happened and only one PostMortem returned
    assert granite_route.call_count == 2
    assert isinstance(result, PostMortem)
    assert result.issue_title == "Test"


@pytest.mark.asyncio
@respx.mock
async def test_granite_401_raises_runtime_error(sample_session, sample_steps, monkeypatch):
    """Verify that a 401 error raises RuntimeError about token expiration."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with 401
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(401, text="Unauthorized")
    )
    
    with pytest.raises(RuntimeError) as exc_info:
        await generate_postmortem(sample_session, sample_steps, "Test root cause")
    
    error_message = str(exc_info.value)
    assert "token expired" in error_message.lower() or "401" in error_message

# Made with Bob
