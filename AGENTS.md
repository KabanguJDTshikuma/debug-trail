# AGENTS.md — Debug Trail

## Project purpose
Debug Trail captures IBM Bob IDE session exports and synthesises them into
structured post-mortems using watsonx.ai Granite. Post-mortems are deployed
to Jira and Slack via watsonx Orchestrate agents.

## Stack
- Python 3.12, Pydantic v2, httpx (async HTTP)
- Typer for CLI, python-dotenv for env vars
- pytest + pytest-asyncio for testing
- watsonx.ai granite-3-8b-instruct for generation
- watsonx Orchestrate for deployment agents

## Conventions
- All source modules in src/
- All tests in tests/, mirroring src/ names
- Pydantic models only in models.py — never define data classes elsewhere
- Never commit .env — use .env.example as documentation
- All async functions must be awaited — no fire-and-forget