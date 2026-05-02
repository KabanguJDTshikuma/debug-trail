# Debug Trail - Complete Project Plan

## Project Overview
Debug Trail is a Python CLI tool that processes IBM Bob IDE session exports, extracts developer reasoning trails using regex, generates structured post-mortems via watsonx.ai Granite, and deploys them to Jira and Slack through watsonx Orchestrate agents.

## Technology Stack
- **Python**: 3.12
- **Data Validation**: Pydantic v2
- **HTTP Client**: httpx (async)
- **CLI Framework**: Typer
- **Environment**: python-dotenv
- **Testing**: pytest + pytest-asyncio
- **AI Model**: watsonx.ai granite-3-8b-instruct
- **Deployment**: watsonx Orchestrate agents

---

## Complete File Structure

```
debug-trail/
├── pyproject.toml                 # Project metadata and dependencies
├── README.md                      # Project documentation
├── AGENTS.md                      # Agent rules (existing)
├── .env.example                   # Environment variable template
├── .gitignore                     # Git ignore patterns
├── bob_sessions/                  # Directory for Bob session exports
├── fixtures/                      # Test fixtures and sample data
├── src/
│   ├── __init__.py               # Package initialization
│   ├── models.py                 # All Pydantic models
│   ├── cli.py                    # Typer CLI application
│   ├── parser.py                 # Bob session markdown parser
│   ├── extractor.py              # Reasoning trail extraction
│   ├── watsonx_client.py         # watsonx.ai API client
│   ├── orchestrate_client.py     # watsonx Orchestrate client
│   ├── postmortem_generator.py   # Post-mortem generation logic
│   ├── rewriter.py               # Product owner rewriter
│   ├── deployer.py               # Jira/Slack deployment
│   ├── config.py                 # Configuration management
│   └── utils.py                  # Utility functions
└── tests/
    ├── __init__.py               # Test package initialization
    ├── conftest.py               # Pytest fixtures and configuration
    ├── test_models.py            # Pydantic model tests
    ├── test_parser.py            # Parser tests
    ├── test_extractor.py         # Extractor tests
    ├── test_watsonx_client.py    # watsonx.ai client tests
    ├── test_orchestrate_client.py # Orchestrate client tests
    ├── test_postmortem_generator.py # Generator tests
    ├── test_rewriter.py          # Rewriter tests
    ├── test_deployer.py          # Deployer tests
    ├── test_cli.py               # CLI tests
    └── fixtures/
        ├── sample_bob_session.md  # Sample Bob session export
        ├── sample_reasoning_trail.json # Sample extracted trail
        └── sample_postmortem.json # Sample post-mortem output
```

---

## Detailed File Specifications

### 1. `pyproject.toml`
**Responsibility**: Project metadata, dependencies, build configuration, and tool settings.

**Key Sections**:
- `[project]`: Name, version, description, authors, Python version requirement
- `[project.dependencies]`: Runtime dependencies (pydantic, httpx, typer, python-dotenv)
- `[project.optional-dependencies]`: Dev dependencies (pytest, pytest-asyncio, pytest-cov, black, ruff)
- `[project.scripts]`: CLI entry point (`debug-trail = "src.cli:app"`)
- `[build-system]`: Build backend configuration
- `[tool.pytest.ini_options]`: Pytest configuration
- `[tool.ruff]`: Linter configuration
- `[tool.black]`: Formatter configuration

**Dependencies**:
```toml
dependencies = [
    "pydantic>=2.0.0",
    "httpx>=0.27.0",
    "typer>=0.12.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "black>=24.0.0",
    "ruff>=0.3.0",
]
```

---

### 2. `src/models.py`
**Responsibility**: All Pydantic v2 data models for type safety and validation.

**Key Classes**:

#### `BobSession`
- **Purpose**: Represents a complete Bob IDE session export
- **Fields**:
  - `session_id: str` - Unique session identifier
  - `timestamp: datetime` - Session start time
  - `task_description: str` - Original user task
  - `raw_content: str` - Full markdown content
  - `metadata: dict[str, Any]` - Additional session metadata

#### `ConversationTurn`
- **Purpose**: Single turn in Bob conversation
- **Fields**:
  - `role: Literal["user", "assistant", "system"]` - Speaker role
  - `content: str` - Message content
  - `timestamp: datetime | None` - Turn timestamp
  - `tool_uses: list[ToolUse]` - Tools used in this turn

#### `ToolUse`
- **Purpose**: Represents a tool invocation
- **Fields**:
  - `tool_name: str` - Name of tool used
  - `parameters: dict[str, Any]` - Tool parameters
  - `result: str | None` - Tool execution result
  - `success: bool` - Whether tool succeeded

#### `ReasoningTrail`
- **Purpose**: Extracted developer reasoning from session
- **Fields**:
  - `session_id: str` - Reference to source session
  - `key_decisions: list[Decision]` - Important decision points
  - `errors_encountered: list[Error]` - Errors and failures
  - `solutions_applied: list[Solution]` - Solutions implemented
  - `tool_sequence: list[str]` - Ordered list of tools used
  - `conversation_summary: str` - High-level summary

#### `Decision`
- **Purpose**: A key decision point in the reasoning trail
- **Fields**:
  - `timestamp: datetime` - When decision was made
  - `context: str` - What led to this decision
  - `decision: str` - The decision made
  - `rationale: str` - Why this decision was made

#### `Error`
- **Purpose**: An error or failure encountered
- **Fields**:
  - `timestamp: datetime` - When error occurred
  - `error_type: str` - Type/category of error
  - `description: str` - Error details
  - `resolution: str | None` - How it was resolved

#### `Solution`
- **Purpose**: A solution or fix applied
- **Fields**:
  - `timestamp: datetime` - When solution was applied
  - `problem: str` - Problem being solved
  - `approach: str` - Solution approach
  - `outcome: str` - Result of solution

#### `PostMortem`
- **Purpose**: Structured post-mortem analysis
- **Fields**:
  - `session_id: str` - Reference to source session
  - `title: str` - Post-mortem title
  - `summary: str` - Executive summary
  - `timeline: list[TimelineEvent]` - Chronological events
  - `root_cause: str` - Root cause analysis
  - `solution: str` - Final solution description
  - `lessons_learned: list[str]` - Key takeaways
  - `impact: str` - Impact assessment
  - `generated_at: datetime` - Generation timestamp

#### `TimelineEvent`
- **Purpose**: Single event in post-mortem timeline
- **Fields**:
  - `timestamp: datetime` - Event time
  - `event_type: Literal["decision", "error", "solution", "milestone"]`
  - `description: str` - Event description

#### `ProductOwnerPostMortem`
- **Purpose**: Rewritten post-mortem for product owner audience
- **Fields**:
  - Inherits from `PostMortem`
  - `business_impact: str` - Business-focused impact
  - `user_facing_changes: list[str]` - User-visible changes
  - `technical_debt: str | None` - Technical debt notes

#### `WatsonxRequest`
- **Purpose**: Request to watsonx.ai API
- **Fields**:
  - `model_id: str` - Model identifier (granite-3-8b-instruct)
  - `input: str` - Prompt text
  - `parameters: dict[str, Any]` - Generation parameters
  - `project_id: str` - watsonx project ID

#### `WatsonxResponse`
- **Purpose**: Response from watsonx.ai API
- **Fields**:
  - `generated_text: str` - Generated content
  - `token_count: int` - Tokens used
  - `finish_reason: str` - Why generation stopped

#### `JiraIssue`
- **Purpose**: Jira issue creation request
- **Fields**:
  - `project_key: str` - Jira project key
  - `issue_type: str` - Issue type (e.g., "Task", "Bug")
  - `summary: str` - Issue title
  - `description: str` - Issue description (markdown)
  - `labels: list[str]` - Issue labels
  - `priority: str | None` - Issue priority

#### `SlackMessage`
- **Purpose**: Slack message payload
- **Fields**:
  - `channel: str` - Slack channel ID or name
  - `text: str` - Message text
  - `blocks: list[dict] | None` - Rich message blocks
  - `thread_ts: str | None` - Thread timestamp for replies

#### `DeploymentResult`
- **Purpose**: Result of deployment to Jira/Slack
- **Fields**:
  - `success: bool` - Whether deployment succeeded
  - `jira_issue_key: str | None` - Created Jira issue key
  - `jira_url: str | None` - Jira issue URL
  - `slack_message_ts: str | None` - Slack message timestamp
  - `slack_channel: str | None` - Slack channel
  - `errors: list[str]` - Any errors encountered

---

### 3. `src/config.py`
**Responsibility**: Configuration management and environment variable loading.

**Key Functions**:

#### `load_config() -> Config`
- Loads configuration from environment variables
- Validates required variables are present
- Returns Config object

#### `Config` (Pydantic BaseSettings)
- **Fields**:
  - `watsonx_api_key: str` - watsonx.ai API key
  - `watsonx_project_id: str` - watsonx project ID
  - `watsonx_url: str` - watsonx API base URL
  - `orchestrate_api_key: str` - watsonx Orchestrate API key
  - `orchestrate_url: str` - Orchestrate API base URL
  - `jira_agent_id: str` - Jira agent ID in Orchestrate
  - `slack_agent_id: str` - Slack agent ID in Orchestrate
  - `model_id: str = "ibm/granite-3-8b-instruct"` - Default model
  - `max_tokens: int = 2048` - Max generation tokens
  - `temperature: float = 0.7` - Generation temperature

**Configuration Sources**:
- Environment variables
- `.env` file (via python-dotenv)
- Default values where appropriate

---

### 4. `src/parser.py`
**Responsibility**: Parse Bob IDE session markdown exports into structured data.

**Key Functions**:

#### `async def parse_bob_session(file_path: str) -> BobSession`
- Reads markdown file from disk
- Extracts session metadata (ID, timestamp, task)
- Parses conversation structure
- Returns BobSession model
- **Raises**: `FileNotFoundError`, `ValueError` for invalid format

#### `def extract_metadata(content: str) -> dict[str, Any]`
- Extracts session metadata from markdown headers
- Parses YAML frontmatter if present
- Returns metadata dictionary

#### `def parse_conversation(content: str) -> list[ConversationTurn]`
- Splits markdown into conversation turns
- Identifies role (user/assistant/system)
- Extracts timestamps if present
- Returns list of ConversationTurn objects

#### `def parse_tool_uses(turn_content: str) -> list[ToolUse]`
- Extracts tool invocations from XML-style tags
- Parses tool parameters
- Extracts tool results
- Returns list of ToolUse objects

**Regex Patterns**:
- Session ID: `r"Session ID:\s*(\S+)"`
- Timestamp: `r"Timestamp:\s*(.+)"`
- User message: `r"^##\s*User\s*$"`
- Assistant message: `r"^##\s*Assistant\s*$"`
- Tool use: `r"<(\w+)>(.*?)</\1>"`

---

### 5. `src/extractor.py`
**Responsibility**: Extract developer reasoning trail from parsed Bob session.

**Key Functions**:

#### `async def extract_reasoning_trail(session: BobSession) -> ReasoningTrail`
- Analyzes conversation turns
- Identifies key decisions
- Extracts errors and solutions
- Builds tool sequence
- Returns ReasoningTrail model

#### `def identify_decisions(turns: list[ConversationTurn]) -> list[Decision]`
- Scans for decision-making patterns
- Extracts context and rationale
- Returns list of Decision objects
- **Patterns**: "I will", "Let's", "The best approach", "Instead of"

#### `def extract_errors(turns: list[ConversationTurn]) -> list[Error]`
- Identifies error messages and failures
- Extracts error context
- Links to resolutions if found
- Returns list of Error objects
- **Patterns**: "Error:", "Failed:", "Exception:", tool failures

#### `def extract_solutions(turns: list[ConversationTurn]) -> list[Solution]`
- Identifies solution implementations
- Extracts problem-solution pairs
- Documents outcomes
- Returns list of Solution objects
- **Patterns**: "Fixed by", "Resolved", "Solution:", successful tool uses

#### `def build_tool_sequence(turns: list[ConversationTurn]) -> list[str]`
- Extracts ordered list of tools used
- Preserves execution order
- Returns list of tool names

#### `def generate_summary(trail: ReasoningTrail) -> str`
- Creates high-level summary of reasoning trail
- Highlights key points
- Returns summary string

---

### 6. `src/watsonx_client.py`
**Responsibility**: Async HTTP client for watsonx.ai API interactions.

**Key Functions**:

#### `class WatsonxClient`
- **Constructor**: `__init__(config: Config)`
  - Initializes httpx.AsyncClient
  - Sets up authentication headers
  - Configures base URL

#### `async def generate(self, prompt: str, **kwargs) -> WatsonxResponse`
- Sends generation request to watsonx.ai
- Handles authentication
- Parses response
- Returns WatsonxResponse model
- **Raises**: `httpx.HTTPError`, `ValueError` for API errors

#### `async def generate_json(self, prompt: str, schema: dict, **kwargs) -> dict`
- Generates JSON output matching schema
- Validates response against schema
- Retries on invalid JSON
- Returns parsed JSON dict
- **Raises**: `ValueError` for invalid JSON after retries

#### `def _build_request(self, prompt: str, **kwargs) -> WatsonxRequest`
- Constructs WatsonxRequest model
- Merges default and custom parameters
- Returns request model

#### `async def close(self)`
- Closes HTTP client connection
- Cleanup method

**HTTP Configuration**:
- Timeout: 60 seconds
- Retries: 3 attempts with exponential backoff
- Headers: Bearer token authentication

---

### 7. `src/postmortem_generator.py`
**Responsibility**: Generate structured post-mortem from reasoning trail using watsonx.ai.

**Key Functions**:

#### `async def generate_postmortem(trail: ReasoningTrail, client: WatsonxClient) -> PostMortem`
- Constructs prompt from reasoning trail
- Calls watsonx.ai for generation
- Parses JSON response into PostMortem model
- Returns PostMortem object
- **Raises**: `ValueError` for generation failures

#### `def build_postmortem_prompt(trail: ReasoningTrail) -> str`
- Creates detailed prompt for Granite model
- Includes reasoning trail context
- Specifies JSON schema
- Returns formatted prompt string

#### `def validate_postmortem(data: dict) -> PostMortem`
- Validates generated JSON against PostMortem schema
- Handles missing fields
- Returns validated PostMortem model
- **Raises**: `ValidationError` for invalid data

**Prompt Template**:
```
You are a technical post-mortem analyst. Analyze the following developer reasoning trail
and generate a structured post-mortem in JSON format.

Reasoning Trail:
{trail_summary}

Key Decisions:
{decisions}

Errors Encountered:
{errors}

Solutions Applied:
{solutions}

Generate a JSON post-mortem with the following structure:
{schema}
```

---

### 8. `src/rewriter.py`
**Responsibility**: Rewrite technical post-mortem for product owner audience.

**Key Functions**:

#### `async def rewrite_for_product_owner(postmortem: PostMortem, client: WatsonxClient) -> ProductOwnerPostMortem`
- Constructs rewriting prompt
- Calls watsonx.ai for rewrite
- Parses response into ProductOwnerPostMortem
- Returns rewritten post-mortem
- **Raises**: `ValueError` for rewrite failures

#### `def build_rewrite_prompt(postmortem: PostMortem) -> str`
- Creates prompt for audience adaptation
- Emphasizes business impact
- Removes technical jargon
- Returns formatted prompt

#### `def validate_po_postmortem(data: dict) -> ProductOwnerPostMortem`
- Validates rewritten JSON
- Ensures business-focused content
- Returns ProductOwnerPostMortem model

**Rewrite Guidelines**:
- Remove technical implementation details
- Focus on business impact and user value
- Use plain language
- Highlight user-facing changes
- Emphasize outcomes over process

---

### 9. `src/orchestrate_client.py`
**Responsibility**: Async HTTP client for watsonx Orchestrate agent interactions.

**Key Functions**:

#### `class OrchestrateClient`
- **Constructor**: `__init__(config: Config)`
  - Initializes httpx.AsyncClient
  - Sets up authentication
  - Configures base URL

#### `async def invoke_agent(self, agent_id: str, input_data: dict) -> dict`
- Invokes Orchestrate agent
- Sends input data
- Waits for completion
- Returns agent response
- **Raises**: `httpx.HTTPError`, `TimeoutError`

#### `async def create_jira_issue(self, issue: JiraIssue) -> str`
- Invokes Jira agent
- Creates issue from JiraIssue model
- Returns created issue key
- **Raises**: `ValueError` for creation failures

#### `async def post_slack_message(self, message: SlackMessage) -> str`
- Invokes Slack agent
- Posts message to channel
- Returns message timestamp
- **Raises**: `ValueError` for posting failures

#### `async def close(self)`
- Closes HTTP client
- Cleanup method

**Agent Invocation Flow**:
1. Submit agent invocation request
2. Poll for completion status
3. Retrieve results
4. Parse and return response

---

### 10. `src/deployer.py`
**Responsibility**: Orchestrate deployment of post-mortems to Jira and Slack.

**Key Functions**:

#### `async def deploy_postmortem(postmortem: PostMortem, orchestrate_client: OrchestrateClient, jira: bool = True, slack: bool = True) -> DeploymentResult`
- Coordinates deployment to multiple platforms
- Handles parallel deployment
- Aggregates results
- Returns DeploymentResult model

#### `async def deploy_to_jira(postmortem: PostMortem, client: OrchestrateClient) -> tuple[str, str]`
- Converts PostMortem to JiraIssue
- Creates Jira issue via Orchestrate
- Returns (issue_key, issue_url)
- **Raises**: `ValueError` for deployment failures

#### `async def deploy_to_slack(postmortem: PostMortem, client: OrchestrateClient) -> tuple[str, str]`
- Formats PostMortem as Slack message
- Posts to configured channel
- Returns (message_ts, channel)
- **Raises**: `ValueError` for posting failures

#### `def format_jira_description(postmortem: PostMortem) -> str`
- Converts PostMortem to Jira markdown
- Formats timeline, root cause, solution
- Returns formatted description

#### `def format_slack_blocks(postmortem: PostMortem) -> list[dict]`
- Converts PostMortem to Slack Block Kit
- Creates rich message layout
- Returns list of block dictionaries

---

### 11. `src/cli.py`
**Responsibility**: Typer-based CLI application with commands and options.

**Key Commands**:

#### `app = typer.Typer()`
- Main Typer application instance

#### `@app.command("process")`
```python
async def process(
    session_file: str = typer.Argument(..., help="Path to Bob session markdown file"),
    output: str = typer.Option("postmortem.json", "--output", "-o", help="Output file path"),
    rewrite: bool = typer.Option(False, "--rewrite", "-r", help="Rewrite for product owner"),
    deploy_jira: bool = typer.Option(True, "--jira/--no-jira", help="Deploy to Jira"),
    deploy_slack: bool = typer.Option(True, "--slack/--no-slack", help="Deploy to Slack"),
)
```
- Main processing command
- Orchestrates full pipeline
- Handles errors gracefully
- Displays progress

**Pipeline Steps**:
1. Load configuration
2. Parse Bob session
3. Extract reasoning trail
4. Generate post-mortem
5. Optionally rewrite for PO
6. Deploy to Jira/Slack
7. Save to output file

#### `@app.command("parse")`
```python
async def parse(
    session_file: str = typer.Argument(..., help="Path to Bob session markdown file"),
    output: str = typer.Option("parsed.json", "--output", "-o", help="Output file path"),
)
```
- Parse Bob session only
- Output parsed session as JSON
- Useful for debugging

#### `@app.command("extract")`
```python
async def extract(
    session_file: str = typer.Argument(..., help="Path to Bob session markdown file"),
    output: str = typer.Option("trail.json", "--output", "-o", help="Output file path"),
)
```
- Parse and extract reasoning trail
- Output trail as JSON
- Useful for testing extraction

#### `@app.command("generate")`
```python
async def generate(
    trail_file: str = typer.Argument(..., help="Path to reasoning trail JSON"),
    output: str = typer.Option("postmortem.json", "--output", "-o", help="Output file path"),
    rewrite: bool = typer.Option(False, "--rewrite", "-r", help="Rewrite for product owner"),
)
```
- Generate post-mortem from trail JSON
- Optionally rewrite
- Output post-mortem as JSON

#### `@app.command("deploy")`
```python
async def deploy(
    postmortem_file: str = typer.Argument(..., help="Path to post-mortem JSON"),
    jira: bool = typer.Option(True, "--jira/--no-jira", help="Deploy to Jira"),
    slack: bool = typer.Option(True, "--slack/--no-slack", help="Deploy to Slack"),
)
```
- Deploy existing post-mortem
- Flexible platform selection
- Display deployment results

**Error Handling**:
- Catch and display user-friendly errors
- Exit with appropriate codes
- Log errors for debugging

**Progress Display**:
- Use typer.echo for status updates
- Show spinners for long operations
- Display success/failure messages

---

### 12. `src/utils.py`
**Responsibility**: Shared utility functions.

**Key Functions**:

#### `def read_file(path: str) -> str`
- Reads file content
- Handles encoding
- Returns file content as string
- **Raises**: `FileNotFoundError`, `IOError`

#### `def write_file(path: str, content: str)`
- Writes content to file
- Creates directories if needed
- Handles encoding
- **Raises**: `IOError`

#### `def read_json(path: str) -> dict`
- Reads and parses JSON file
- Returns parsed dictionary
- **Raises**: `FileNotFoundError`, `json.JSONDecodeError`

#### `def write_json(path: str, data: dict | BaseModel)`
- Writes data as formatted JSON
- Handles Pydantic models
- Creates directories if needed
- **Raises**: `IOError`

#### `def format_timestamp(dt: datetime) -> str`
- Formats datetime for display
- Returns ISO 8601 string

#### `def parse_timestamp(s: str) -> datetime`
- Parses timestamp string
- Handles multiple formats
- Returns datetime object
- **Raises**: `ValueError` for invalid format

---

## Testing Strategy

### Test Files and Coverage

#### `tests/conftest.py`
**Responsibility**: Pytest fixtures and configuration.

**Key Fixtures**:
- `sample_bob_session() -> BobSession` - Sample session data
- `sample_reasoning_trail() -> ReasoningTrail` - Sample trail
- `sample_postmortem() -> PostMortem` - Sample post-mortem
- `mock_watsonx_client() -> Mock` - Mocked watsonx client
- `mock_orchestrate_client() -> Mock` - Mocked Orchestrate client
- `temp_session_file() -> str` - Temporary session file
- `config() -> Config` - Test configuration

#### `tests/test_models.py`
**Tests**:
- Pydantic model validation
- Field constraints
- Serialization/deserialization
- Model relationships

#### `tests/test_parser.py`
**Tests**:
- Markdown parsing accuracy
- Metadata extraction
- Conversation turn parsing
- Tool use extraction
- Error handling for malformed input

#### `tests/test_extractor.py`
**Tests**:
- Decision identification
- Error extraction
- Solution extraction
- Tool sequence building
- Summary generation

#### `tests/test_watsonx_client.py`
**Tests**:
- API request construction
- Response parsing
- Error handling
- JSON generation
- Retry logic

#### `tests/test_orchestrate_client.py`
**Tests**:
- Agent invocation
- Jira issue creation
- Slack message posting
- Error handling
- Timeout handling

#### `tests/test_postmortem_generator.py`
**Tests**:
- Prompt construction
- Post-mortem generation
- JSON validation
- Error handling

#### `tests/test_rewriter.py`
**Tests**:
- Rewrite prompt construction
- Product owner rewriting
- Content transformation
- Validation

#### `tests/test_deployer.py`
**Tests**:
- Jira deployment
- Slack deployment
- Parallel deployment
- Result aggregation
- Error handling

#### `tests/test_cli.py`
**Tests**:
- Command execution
- Argument parsing
- Error handling
- Output generation
- Integration tests

### Test Fixtures

#### `tests/fixtures/sample_bob_session.md`
- Complete Bob session export
- Multiple conversation turns
- Tool uses and results
- Errors and solutions

#### `tests/fixtures/sample_reasoning_trail.json`
- Extracted reasoning trail
- Decisions, errors, solutions
- Tool sequence

#### `tests/fixtures/sample_postmortem.json`
- Generated post-mortem
- All required fields
- Timeline events

---

## Configuration and Environment

### `.env.example`
```bash
# watsonx.ai Configuration
WATSONX_API_KEY=your_api_key_here
WATSONX_PROJECT_ID=your_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com

# watsonx Orchestrate Configuration
ORCHESTRATE_API_KEY=your_orchestrate_key_here
ORCHESTRATE_URL=https://orchestrate.ibm.com/api/v1
JIRA_AGENT_ID=your_jira_agent_id
SLACK_AGENT_ID=your_slack_agent_id

# Model Configuration
MODEL_ID=ibm/granite-3-8b-instruct
MAX_TOKENS=2048
TEMPERATURE=0.7
```

### `.gitignore`
```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
.venv/
venv/
ENV/
env/

# Environment variables
.env

# IDE
.vscode/
.idea/
*.swp
*.swo

# Testing
.pytest_cache/
.coverage
htmlcov/

# Secrets
secrets/
*.key

# Bob sessions (optional - user may want to track these)
# bob_sessions/

# Output files
*.json
!tests/fixtures/*.json
```

---

## Architecture Diagram

```mermaid
graph TB
    A[Bob Session MD File] --> B[Parser]
    B --> C[BobSession Model]
    C --> D[Extractor]
    D --> E[ReasoningTrail Model]
    E --> F[PostMortem Generator]
    F --> G[watsonx.ai Client]
    G --> H[PostMortem Model]
    H --> I{Rewrite?}
    I -->|Yes| J[Rewriter]
    J --> G
    G --> K[ProductOwnerPostMortem]
    I -->|No| L[Deployer]
    K --> L
    L --> M[Orchestrate Client]
    M --> N[Jira Agent]
    M --> O[Slack Agent]
    N --> P[Jira Issue]
    O --> Q[Slack Message]
    P --> R[DeploymentResult]
    Q --> R
    
    style A fill:#e1f5ff
    style H fill:#fff4e1
    style K fill:#fff4e1
    style R fill:#e8f5e9
```

---

## Data Flow

### 1. Parse Phase
```
Bob Session MD → Parser → BobSession Model
```

### 2. Extract Phase
```
BobSession → Extractor → ReasoningTrail Model
```

### 3. Generate Phase
```
ReasoningTrail → PostMortem Generator → watsonx.ai → PostMortem Model
```

### 4. Rewrite Phase (Optional)
```
PostMortem → Rewriter → watsonx.ai → ProductOwnerPostMortem Model
```

### 5. Deploy Phase
```
PostMortem → Deployer → Orchestrate Client → Jira/Slack Agents → DeploymentResult
```

---

## CLI Usage Examples

### Process complete pipeline
```bash
debug-trail process bob_sessions/session_123.md --output results/postmortem.json
```

### Process with product owner rewrite
```bash
debug-trail process bob_sessions/session_123.md --rewrite --output results/po_postmortem.json
```

### Process without deployment
```bash
debug-trail process bob_sessions/session_123.md --no-jira --no-slack
```

### Parse only
```bash
debug-trail parse bob_sessions/session_123.md --output parsed.json
```

### Extract reasoning trail
```bash
debug-trail extract bob_sessions/session_123.md --output trail.json
```

### Generate from existing trail
```bash
debug-trail generate trail.json --output postmortem.json
```

### Deploy existing post-mortem
```bash
debug-trail deploy postmortem.json --jira --slack
```

---

## Error Handling Strategy

### Error Types
1. **File Errors**: Missing files, invalid paths
2. **Parse Errors**: Malformed markdown, invalid format
3. **Validation Errors**: Invalid Pydantic models
4. **API Errors**: watsonx.ai or Orchestrate failures
5. **Network Errors**: Timeouts, connection failures
6. **Generation Errors**: Invalid JSON, schema mismatches

### Error Handling Approach
- Use try-except blocks at function boundaries
- Raise specific exceptions with clear messages
- Log errors for debugging
- Display user-friendly error messages in CLI
- Exit with appropriate codes (0=success, 1=error)

---

## Development Workflow

### Setup
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install -e ".[dev]"

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

### Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_parser.py

# Run with verbose output
pytest -v
```

### Linting and Formatting
```bash
# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type checking (optional)
mypy src/
```

### Running CLI
```bash
# Install in development mode
pip install -e .

# Run commands
debug-trail process bob_sessions/sample.md
```

---

## Next Steps for Implementation

1. **Setup Project Structure**
   - Create all directories
   - Initialize pyproject.toml
   - Setup .env.example and .gitignore

2. **Implement Core Models**
   - Define all Pydantic models in models.py
   - Add validation rules
   - Test model serialization

3. **Implement Parser**
   - Write regex patterns
   - Implement parsing functions
   - Add error handling
   - Write tests

4. **Implement Extractor**
   - Write extraction logic
   - Implement pattern matching
   - Add tests

5. **Implement watsonx Client**
   - Setup HTTP client
   - Implement API calls
   - Add retry logic
   - Write tests with mocks

6. **Implement Post-mortem Generator**
   - Write prompt templates
   - Implement generation logic
   - Add validation
   - Write tests

7. **Implement Rewriter**
   - Write rewrite prompts
   - Implement rewriting logic
   - Write tests

8. **Implement Orchestrate Client**
   - Setup HTTP client
   - Implement agent invocations
   - Write tests with mocks

9. **Implement Deployer**
   - Write deployment logic
   - Implement formatters
   - Write tests

10. **Implement CLI**
    - Define commands
    - Add argument parsing
    - Implement pipeline orchestration
    - Write integration tests

11. **Documentation**
    - Write comprehensive README
    - Add usage examples
    - Document API credentials setup
    - Add troubleshooting guide

12. **Testing and Validation**
    - Achieve >80% test coverage
    - Test with real Bob sessions
    - Validate watsonx.ai integration
    - Test Orchestrate deployment

---

## Success Criteria

- ✅ All Pydantic models defined and validated
- ✅ Parser correctly extracts Bob session data
- ✅ Extractor identifies reasoning trail elements
- ✅ watsonx.ai integration generates valid post-mortems
- ✅ Rewriter produces product-owner-friendly content
- ✅ Orchestrate agents successfully deploy to Jira/Slack
- ✅ CLI provides intuitive commands
- ✅ Test coverage >80%
- ✅ All async operations properly awaited
- ✅ Error handling comprehensive
- ✅ Documentation complete
