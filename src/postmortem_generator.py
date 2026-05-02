"""
Post-mortem generator using watsonx.ai Granite models.

This module generates structured post-mortem reports from debugging sessions
using IBM watsonx.ai's Granite language models.
"""

import json
import os
import re
from dotenv import load_dotenv
from src.models import SessionData, ReasoningStep, PostMortem
from src.session_analyzer import analyze_session
from src.watsonx_client import get_iam_token, chat_complete


async def generate_postmortem(
    session: SessionData,
    steps: list[ReasoningStep],
    root_cause: str
) -> PostMortem:
    """
    Generate a structured post-mortem report using watsonx.ai Granite.
    
    Args:
        session: Parsed session data
        steps: List of reasoning steps from session analysis
        root_cause: Identified root cause of the issue
        
    Returns:
        PostMortem object with synthesized analysis
        
    Raises:
        RuntimeError: If post-mortem generation fails
    """
    try:
        # Load environment variables
        load_dotenv()
        api_key = os.getenv("WATSONX_API_KEY")
        project_id = os.getenv("WATSONX_PROJECT_ID")
        base_url = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
        
        if not api_key:
            raise ValueError("WATSONX_API_KEY environment variable not set")
        if not project_id:
            raise ValueError("WATSONX_PROJECT_ID environment variable not set")
        
        # Get IAM token
        token = await get_iam_token(api_key)
        
        # Build system prompt
        system_prompt = (
            "You are a senior engineering post-mortem writer. "
            "Respond with a single JSON object only. "
            "No markdown fences, no explanation, just the JSON."
        )
        
        # Build user prompt with session details
        user_prompt = _build_user_prompt(session, steps, root_cause)
        
        # Call watsonx.ai Granite model
        model_id = "ibm/granite-3-8b-instruct"
        response_text = await chat_complete(
            token=token,
            base_url=base_url,
            project_id=project_id,
            model_id=model_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
        
        # Parse JSON response
        parsed_data = _parse_json_response(response_text)
        
        # Construct PostMortem object
        postmortem = PostMortem(
            issue_title=parsed_data["issue_title"],
            root_cause=parsed_data["root_cause"],
            reasoning_trail=steps,
            prevention=parsed_data["prevention"],
            tags=parsed_data["tags"],
            session_duration_ms=session.duration_ms,
            audience="developer"
        )
        
        return postmortem
        
    except Exception as e:
        raise RuntimeError(f"Failed to generate post-mortem: {str(e)}") from e


def _build_user_prompt(
    session: SessionData,
    steps: list[ReasoningStep],
    root_cause: str
) -> str:
    """
    Build the user prompt for Granite with session details.
    
    Args:
        session: Session data
        steps: Reasoning steps
        root_cause: Root cause description
        
    Returns:
        Formatted user prompt string
    """
    # Format reasoning steps as numbered list
    steps_text = "\n".join([
        f"{step.step_number}. [{step.outcome}] {step.description}"
        for step in steps
    ])
    
    prompt = f"""Generate a post-mortem report for this debugging session:

Task: {session.task_title}

Root Cause:
{root_cause}

Reasoning Steps:
{steps_text}

Return a JSON object with these exact keys:
- issue_title: A concise title for the issue (string)
- root_cause: A clear explanation in 2-3 sentences (string)
- prevention: Specific actionable steps to prevent this in the future (string)
- tags: An array of 3-6 relevant tags (array of strings)

Remember: Return ONLY the JSON object, no markdown formatting."""
    
    return prompt


def _parse_json_response(response_text: str) -> dict:
    """
    Parse JSON from Granite's response, handling markdown fences.
    
    Args:
        response_text: Raw response from Granite
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        ValueError: If JSON parsing fails
    """
    # Try parsing directly first
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # Try stripping markdown code fences
    # Pattern matches ```json\n{...}\n``` or ```{...}```
    cleaned = re.sub(r'^```(?:json)?\s*\n?', '', response_text.strip())
    cleaned = re.sub(r'\n?```\s*$', '', cleaned)
    
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Failed to parse JSON from Granite response. "
            f"Response text: {response_text[:200]}..."
        ) from e

# Made with Bob
