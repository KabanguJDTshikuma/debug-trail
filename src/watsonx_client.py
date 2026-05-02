"""
WatsonX AI client for IAM authentication and chat completion.

This module provides async functions for authenticating with IBM Cloud IAM
and making chat completion requests to watsonx.ai models.
"""

import asyncio
import httpx
from typing import Any


async def get_iam_token(api_key: str) -> str:
    """
    Obtain an IAM access token from IBM Cloud.
    
    Args:
        api_key: IBM Cloud API key
        
    Returns:
        IAM access token for authenticating with watsonx.ai
        
    Raises:
        RuntimeError: If the token request fails
    """
    url = "https://iam.cloud.ibm.com/identity/token"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }
    body = f"grant_type=urn:ibm:params:oauth:grant-type:apikey&apikey={api_key}"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=headers, content=body)
        
        if response.status_code != 200:
            # Never log the api_key
            raise RuntimeError(
                f"IAM token request failed with status {response.status_code}: {response.text}"
            )
        
        data = response.json()
        return data["access_token"]


async def chat_complete(
    token: str,
    base_url: str,
    project_id: str,
    model_id: str,
    system_prompt: str,
    user_prompt: str
) -> str:
    """
    Make a chat completion request to watsonx.ai.
    
    Args:
        token: IAM access token
        base_url: WatsonX API base URL
        project_id: WatsonX project ID
        model_id: Model identifier (e.g., 'granite-3-8b-instruct')
        system_prompt: System message content
        user_prompt: User message content
        
    Returns:
        Generated text response from the model
        
    Raises:
        RuntimeError: If the request fails or token is expired
    """
    url = f"{base_url}/ml/v1/text/chat?version=2023-05-29"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {
        "model_id": model_id,
        "project_id": project_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_new_tokens": 1200
    }
    
    # Log only safe information
    print(f"Making chat completion request with model: {model_id}")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        
        # Log status code
        print(f"Chat completion response status: {response.status_code}")
        
        # Handle 401 - token expired
        if response.status_code == 401:
            raise RuntimeError("IAM token expired — call get_iam_token again")
        
        # Handle 5xx errors with retry
        if 500 <= response.status_code < 600:
            print(f"Server error {response.status_code}, retrying after 2 seconds...")
            await asyncio.sleep(2)
            
            # Retry once
            response = await client.post(url, headers=headers, json=payload)
            print(f"Retry response status: {response.status_code}")
            
            if 500 <= response.status_code < 600:
                raise RuntimeError(
                    f"Chat completion failed after retry with status {response.status_code}: {response.text}"
                )
        
        # Handle other non-200 responses
        if response.status_code != 200:
            raise RuntimeError(
                f"Chat completion failed with status {response.status_code}: {response.text}"
            )
        
        # Extract response content
        data = response.json()
        return data["choices"][0]["message"]["content"]

# Made with Bob
