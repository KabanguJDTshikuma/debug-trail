"""
Debug Trail CLI - Generate post-mortems from Bob IDE sessions.

Main entry point for the Debug Trail application.
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from src.session_parser import parse_session_file
from src.session_analyzer import analyze_session
from src.postmortem_generator import generate_postmortem
from src.audience_adapter import adapt_postmortem
from src.orchestrate_client import push_to_jira

# Initialize Typer app and Rich console
app = typer.Typer()
console = Console()

# Version
__version__ = "0.1.0"


@app.callback()
def callback():
    """
    Debug Trail - Generate structured post-mortems from Bob IDE debugging sessions.
    """
    console.print(f"[bold cyan]Debug Trail[/bold cyan] v{__version__}", style="bold")
    console.print()


@app.command()
def run(
    session: Path = typer.Option(
        ...,
        "--session",
        help="Path to Bob IDE exported session .md file",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
    ),
    ticket: Optional[str] = typer.Option(
        None,
        "--ticket",
        help="Jira ticket ID to post the post-mortem to"
    ),
    audience: str = typer.Option(
        "developer",
        "--audience",
        help="Target audience: developer or product-owner"
    )
):
    """
    Generate a post-mortem report from a Bob IDE session export.
    
    This command parses the session, analyzes reasoning steps, generates
    a structured post-mortem using watsonx.ai Granite, and optionally
    posts it to Jira.
    """
    # Load environment variables
    load_dotenv()
    
    # Validate audience
    if audience not in ("developer", "product-owner"):
        console.print(
            f"[bold red]Error:[/bold red] Invalid audience '{audience}'. "
            "Must be 'developer' or 'product-owner'."
        )
        sys.exit(1)
    
    try:
        # Step 1: Parse session file
        console.print("[dim][1/5] Parsing session file...[/dim]")
        session_data = parse_session_file(session)
        console.print(f"[green]✓[/green] Parsed {len(session_data.messages)} messages")
        
        # Step 2: Analyze session
        console.print("[dim][2/5] Analyzing reasoning steps...[/dim]")
        steps, root_cause = analyze_session(session_data)
        console.print(f"[green]✓[/green] Identified {len(steps)} reasoning steps")
        
        # Step 3: Generate post-mortem
        console.print("[dim][3/5] Generating post-mortem with watsonx.ai Granite...[/dim]")
        postmortem = asyncio.run(
            generate_postmortem(session_data, steps, root_cause)
        )
        console.print("[green]✓[/green] Post-mortem generated")
        
        # Step 4: Adapt for audience if needed
        if audience == "product-owner":
            console.print("[dim][4/5] Adapting for product owner audience...[/dim]")
            postmortem = asyncio.run(adapt_postmortem(postmortem, "product-owner"))
            console.print("[green]✓[/green] Adapted for product owner")
        else:
            console.print("[dim][4/5] Using developer audience (no adaptation needed)[/dim]")
        
        # Step 5: Display post-mortem
        console.print("[dim][5/5] Formatting output...[/dim]")
        _display_postmortem(postmortem)
        
        # Step 6: Post to Jira if ticket provided
        if ticket:
            console.print()
            console.print(f"[dim]Posting to Jira ticket {ticket}...[/dim]")
            comment_url = asyncio.run(push_to_jira(postmortem, ticket))
            console.print(f"[green]✓[/green] Posted to Jira: {comment_url}")
        
        console.print()
        console.print("[bold green]Post-mortem generation complete![/bold green]")
        
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] File not found: {e}")
        sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Invalid data: {e}")
        sys.exit(1)
    except RuntimeError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}")
        console.print("[dim]Check your .env configuration and try again.[/dim]")
        sys.exit(1)


def _display_postmortem(pm) -> None:
    """
    Display a formatted post-mortem report using Rich.
    
    Args:
        pm: PostMortem object to display
    """
    # Build the content
    content = Text()
    
    # Issue Title
    content.append("Issue: ", style="bold cyan")
    content.append(f"{pm.issue_title}\n\n", style="bold")
    
    # Audience
    content.append("Audience: ", style="bold cyan")
    content.append(f"{pm.audience}\n\n", style="dim")
    
    # Root Cause
    content.append("Root Cause:\n", style="bold yellow")
    content.append(f"{pm.root_cause}\n\n")
    
    # Reasoning Trail
    content.append("Reasoning Trail:\n", style="bold magenta")
    for step in pm.reasoning_trail:
        outcome_style = {
            "dead-end": "red",
            "insight": "green",
            "confirmed-fix": "bright_green",
            "prevention": "blue"
        }.get(step.outcome, "white")
        
        content.append(f"{step.step_number}. ", style="bold")
        content.append(f"[{step.outcome}] ", style=outcome_style)
        content.append(f"{step.description}\n")
    content.append("\n")
    
    # Prevention
    content.append("Prevention:\n", style="bold green")
    content.append(f"{pm.prevention}\n\n")
    
    # Tags
    content.append("Tags: ", style="bold cyan")
    content.append(", ".join(pm.tags), style="dim")
    content.append("\n\n")
    
    # Session Duration
    duration_sec = pm.session_duration_ms / 1000
    duration_min = duration_sec / 60
    content.append("Session Duration: ", style="bold cyan")
    content.append(f"{duration_min:.1f} minutes", style="dim")
    
    # Display in a panel
    panel = Panel(
        content,
        title="[bold]Post-Mortem Report[/bold]",
        border_style="cyan",
        padding=(1, 2)
    )
    
    console.print()
    console.print(panel)


if __name__ == "__main__":
    app()

# Made with Bob
