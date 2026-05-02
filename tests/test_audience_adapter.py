"""
Tests for audience adapter functionality.
"""

import pytest
import respx
import httpx
from src.audience_adapter import adapt_postmortem
from src.models import PostMortem, ReasoningStep


@pytest.fixture
def sample_postmortem() -> PostMortem:
    """Create a sample technical post-mortem for testing."""
    return PostMortem(
        issue_title="Django Payment View Timeout",
        root_cause="The process_payment() function was called without await in an async Django view, causing blocking I/O that prevented the event loop from processing other requests.",
        reasoning_trail=[
            ReasoningStep(
                step_number=1,
                description="User reported timeout for orders over £500",
                outcome="dead-end",
                code_reference="payments/views.py:18"
            ),
            ReasoningStep(
                step_number=2,
                description="Identified missing await on process_payment() call",
                outcome="insight",
                code_reference="payments/views.py:18"
            ),
            ReasoningStep(
                step_number=3,
                description="Added await sync_to_async wrapper",
                outcome="confirmed-fix",
                code_reference=None
            ),
        ],
        prevention="Add async/await linting rules using pylint-async. Include async boundary checks in code review checklist. Add pytest tests for async function calls.",
        tags=["async", "django", "payment", "timeout", "python"],
        session_duration_ms=7234000,
        audience="developer"
    )


@pytest.mark.asyncio
async def test_developer_audience_returns_unchanged(sample_postmortem):
    """Verify that developer audience returns identical object."""
    result = await adapt_postmortem(sample_postmortem, "developer")
    
    # Should be the exact same object
    assert result is sample_postmortem
    assert result.root_cause == sample_postmortem.root_cause
    assert result.prevention == sample_postmortem.prevention
    assert result.audience == "developer"


@pytest.mark.asyncio
@respx.mock
async def test_product_owner_makes_granite_call(sample_postmortem, monkeypatch):
    """Verify that a second Granite call is made for product owner adaptation."""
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
                    "content": '{"root_cause":"The payment system was not properly configured to handle large transactions.","prevention":"Implement better testing for high-value orders and add monitoring alerts."}'
                }
            }]
        })
    )
    
    result = await adapt_postmortem(sample_postmortem, "product-owner")
    
    # Verify Granite was called
    assert granite_route.called
    assert granite_route.call_count == 1
    
    # Verify the request contains the original content
    import json
    request_json = json.loads(granite_route.calls[0].request.content)
    assert "messages" in request_json
    user_message = request_json["messages"][1]["content"]
    assert sample_postmortem.root_cause in user_message
    assert sample_postmortem.prevention in user_message


@pytest.mark.asyncio
@respx.mock
async def test_product_owner_output_has_no_code_references(sample_postmortem, monkeypatch):
    """Verify that adapted output contains no code references."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with business-friendly response (no code references)
    business_response = {
        "root_cause": "The payment system was blocking when processing large transactions, preventing other customers from completing their purchases during peak times.",
        "prevention": "Implement automated testing for high-value transactions and add real-time monitoring to detect performance issues before they impact customers."
    }
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content": str(business_response).replace("'", '"')}}]
        })
    )
    
    result = await adapt_postmortem(sample_postmortem, "product-owner")
    
    # Verify no code references in adapted content
    code_indicators = ['.py', 'await', 'async', 'def ', 'import']
    
    for indicator in code_indicators:
        assert indicator not in result.root_cause, \
            f"Found code reference '{indicator}' in root_cause: {result.root_cause}"
        assert indicator not in result.prevention, \
            f"Found code reference '{indicator}' in prevention: {result.prevention}"
    
    # Verify audience was updated
    assert result.audience == "product-owner"
    
    # Verify other fields remain unchanged
    assert result.issue_title == sample_postmortem.issue_title
    assert result.reasoning_trail == sample_postmortem.reasoning_trail
    assert result.tags == sample_postmortem.tags
    assert result.session_duration_ms == sample_postmortem.session_duration_ms


@pytest.mark.asyncio
@respx.mock
async def test_product_owner_preserves_immutability(sample_postmortem, monkeypatch):
    """Verify that adaptation creates a new PostMortem object (immutability)."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{
                "message": {
                    "content": '{"root_cause":"Business friendly cause","prevention":"Business friendly prevention"}'
                }
            }]
        })
    )
    
    original_root_cause = sample_postmortem.root_cause
    original_prevention = sample_postmortem.prevention
    
    result = await adapt_postmortem(sample_postmortem, "product-owner")
    
    # Verify original is unchanged (immutability)
    assert sample_postmortem.root_cause == original_root_cause
    assert sample_postmortem.prevention == original_prevention
    assert sample_postmortem.audience == "developer"
    
    # Verify result is different
    assert result is not sample_postmortem
    assert result.root_cause != original_root_cause
    assert result.prevention != original_prevention
    assert result.audience == "product-owner"


@pytest.mark.asyncio
@respx.mock
async def test_product_owner_handles_markdown_wrapped_json(sample_postmortem, monkeypatch):
    """Verify that markdown-wrapped JSON is handled correctly."""
    monkeypatch.setenv("WATSONX_API_KEY", "test_api_key")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test_project_id")
    
    # Mock IAM token
    respx.post("https://iam.cloud.ibm.com/identity/token").mock(
        return_value=httpx.Response(200, json={"access_token": "test_token"})
    )
    
    # Mock watsonx.ai with markdown-wrapped JSON
    markdown_json = '```json\n{"root_cause":"Business cause","prevention":"Business prevention"}\n```'
    respx.post("https://us-south.ml.cloud.ibm.com/ml/v1/text/chat").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content": markdown_json}}]
        })
    )
    
    result = await adapt_postmortem(sample_postmortem, "product-owner")
    
    # Verify parsing succeeded
    assert result.root_cause == "Business cause"
    assert result.prevention == "Business prevention"
    assert result.audience == "product-owner"

# Made with Bob
