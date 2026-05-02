# /postmortem - Generate Post-Mortem from Bob Session

## Description

Generate a structured post-mortem report from a Bob IDE debugging session using watsonx.ai Granite. The post-mortem analyzes the reasoning trail, identifies root causes, and provides prevention strategies. Optionally deploys the report to Jira and Slack via watsonx Orchestrate.

## Steps

1. **Export Session History**
   - Tell the user: "Please export your current task session via Views > More Actions > History > Export task history"
   - Wait for confirmation that they have exported the file

2. **Get Session File Path**
   - Ask: "What is the path to the exported session markdown file?"
   - Example: `bob_sessions/task_20260502_django_payment_timeout.md`
   - Validate that the file exists

3. **Get Jira Ticket (Optional)**
   - Ask: "What is the Jira ticket number for this issue? (Press Enter to skip)"
   - Example: `PROJ-1234`
   - If provided, this will be used when posting to Jira

4. **Get Target Audience**
   - Ask: "Who is the target audience for this post-mortem?"
   - Options:
     - `developer` - Technical report with code references (default)
     - `product-owner` - Plain English focused on business impact
   - Default to `developer` if not specified

5. **Run Post-Mortem Generation**
   - Execute the command:
     ```bash
     python -m src.main run --session [path] --ticket [ticket] --audience [audience]
     ```
   - Display progress as the tool:
     - Parses the session file
     - Analyzes reasoning steps
     - Generates post-mortem with Granite
     - Adapts for target audience (if product-owner)

6. **Display Post-Mortem**
   - Show the formatted post-mortem output including:
     - Issue title
     - Root cause
     - Reasoning trail with outcomes
     - Prevention strategies
     - Tags
     - Session duration

7. **Confirm Jira Deployment**
   - If a Jira ticket was provided, ask: "Would you like to post this post-mortem to Jira ticket [ticket]? (yes/no)"
   - If yes, the tool will deploy via watsonx Orchestrate Jira agent
   - If no, skip deployment

8. **Confirm Slack Notification**
   - Ask: "Would you like to notify the team via Slack? (yes/no)"
   - If yes, the tool will post via watsonx Orchestrate Slack agent
   - If no, skip notification

## Example Usage

### Basic Usage (Developer Audience)
```
User: /postmortem
Bob: Please export your current task session via Views > More Actions > History > Export task history
User: Done
Bob: What is the path to the exported session markdown file?
User: bob_sessions/django_timeout_debug.md
Bob: What is the Jira ticket number for this issue? (Press Enter to skip)
User: BACKEND-456
Bob: Who is the target audience for this post-mortem? (developer/product-owner)
User: developer
Bob: [Runs: python -m src.main run --session bob_sessions/django_timeout_debug.md --ticket BACKEND-456 --audience developer]
Bob: [Displays formatted post-mortem]
Bob: Would you like to post this post-mortem to Jira ticket BACKEND-456? (yes/no)
User: yes
Bob: ✓ Posted to Jira
Bob: Would you like to notify the team via Slack? (yes/no)
User: yes
Bob: ✓ Posted to Slack #engineering channel
```

### Product Owner Audience
```
User: /postmortem
Bob: Please export your current task session via Views > More Actions > History > Export task history
User: Done
Bob: What is the path to the exported session markdown file?
User: bob_sessions/payment_issue.md
Bob: What is the Jira ticket number for this issue? (Press Enter to skip)
User: [Enter]
Bob: Who is the target audience for this post-mortem? (developer/product-owner)
User: product-owner
Bob: [Runs: python -m src.main run --session bob_sessions/payment_issue.md --audience product-owner]
Bob: [Displays business-friendly post-mortem with no code references]
Bob: Would you like to notify the team via Slack? (yes/no)
User: no
Bob: Post-mortem generation complete. You can manually share the report as needed.
```

## Notes

- The session file must be a valid Bob IDE export in markdown format
- Environment variables must be configured in `.env` (see `.env.example`)
- Jira and Slack deployment requires watsonx Orchestrate agents to be configured
- The tool uses watsonx.ai Granite 3 8B Instruct model for generation
- Post-mortems are immutable once generated (Pydantic frozen model)