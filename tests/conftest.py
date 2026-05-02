"""
Pytest configuration and shared fixtures for Debug Trail tests.
"""

from pathlib import Path
import pytest
from src.session_parser import parse_session_file
from src.models import SessionData


@pytest.fixture(scope="session")
def sample_session_path() -> Path:
    """
    Return the path to the sample Bob IDE session fixture.
    
    Session-scoped to match the parsed_session fixture that depends on it.
    
    Returns:
        Path to fixtures/sample_bob_session.md
    """
    return Path(__file__).parent.parent / "fixtures" / "sample_bob_session.md"


@pytest.fixture(scope="session")
def parsed_session(sample_session_path: Path) -> SessionData:
    """
    Parse the sample session file once per test session.
    
    This fixture is scoped to 'session' to avoid re-parsing the same file
    for every test, improving test performance.
    
    Args:
        sample_session_path: Path fixture to the sample session file
        
    Returns:
        Parsed SessionData object
    """
    return parse_session_file(sample_session_path)

# Made with Bob
