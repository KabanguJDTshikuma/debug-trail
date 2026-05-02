"""
Audience adapter for post-mortem reports.

This module adapts technical post-mortems for different audiences,
translating engineering terminology into business-friendly language
for product owners.
"""

import json
import os
import re
from typing import Literal
from dotenv import load_dotenv
from src.models import PostMortem
from src.watsonx_client import get_iam_token, chat_complete


async def adapt_postmortem(
    pm: PostMortem,
    audience: Literal['developer', 'product-owner']
) -> PostMortem:
    """
    Adapt a post-mortem report for a specific audience.
    
    For developers, returns the post-mortem unchanged as it's already technical.
    For product owners, translates technical content into plain English focused
    on business impact.
    
    Args:
        pm: Original post-mortem report
        audience: Target audience ('developer' or 'product-owner')
        
    Returns:
        PostMortem adapted for the target audience
        
    Raises:
        RuntimeError: If adaptation fails
    """
    # Developer audience - return unchanged
    if audience == 'developer':
        return pm
    
    # Product owner audience - translate to plain English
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
            "You are a technical writer who translates engineering post-mortems "
            "for non-technical product owners. Respond with JSON only. No markdown."
        )
        
        # Build user prompt
        user_prompt = f"""Rewrite the following technical post-mortem content for a product owner audience.

Original Root Cause:
{pm.root_cause}

Original Prevention:
{pm.prevention}

Instructions:
- Use plain English with no code references
- Remove file names, function names, library names
- Focus on business impact and what was done
- Explain what was fixed and how to prevent recurrence
- Keep it concise and clear

Return JSON with these exact keys:
- root_cause: The rewritten root cause explanation (string)
- prevention: The rewritten prevention steps (string)

Remember: Return ONLY the JSON object."""
        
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
        
        # Create new PostMortem with updated content using Pydantic v2 model_copy
        adapted_pm = pm.model_copy(update={
            'root_cause': parsed_data['root_cause'],
            'prevention': parsed_data['prevention'],
            'audience': 'product-owner'
        })
        
        return adapted_pm
        
    except Exception as e:
        raise RuntimeError(f"Failed to adapt post-mortem for product owner: {str(e)}") from e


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
