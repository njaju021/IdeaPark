from datetime import datetime
import pytest

from idea_parker import cli, storage
from idea_parker.models import Idea

class DummyArgs:
    """Mock arguments namespace for argparse commands."""
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

@pytest.fixture
def temp_ideas_root(tmp_path, monkeypatch):
    """Sets a temporary directory as the IDEA_PARKER_ROOT for tests."""
    ideas_dir = tmp_path / "ideas"
    ideas_dir.mkdir()
    monkeypatch.setenv("IDEA_PARKER_ROOT", str(ideas_dir))
    monkeypatch.setenv("IDEA_PARKER_PROVIDER", "local")
    return ideas_dir

def test_cli_park_basic(temp_ideas_root, capsys):
    # Setup args
    args = DummyArgs(
        title="Leave planner dashboard",
        tags="work,jira",
        horizon="today",
        note="Initial design details.",
        link=["https://jira.example.com/ticket-1"]
    )
    
    # Run
    cli.cmd_park(args)
    
    # Assert
    captured = capsys.readouterr()
    assert "Successfully parked new idea" in captured.out
    
    ideas = storage.list_all_ideas()
    assert len(ideas) == 1
    idea = ideas[0]
    assert idea.title == "Leave planner dashboard"
    assert idea.tags == ["work", "jira"]
    assert idea.horizon == "today"
    assert idea.source_links == ["https://jira.example.com/ticket-1"]
    
    notes = storage.read_notes(idea)
    assert "Initial design details." in notes

def test_cli_list(temp_ideas_root, capsys):
    # Setup some data
    now_iso = datetime.now().isoformat()
    idea1 = Idea(id="2026-06-18-0001", title="Task A", created_at=now_iso, updated_at=now_iso, status="parked", tags=["work"])
    storage.create_idea(idea1, "Notes A")
    
    idea2 = Idea(id="2026-06-18-0002", title="Task B", created_at=now_iso, updated_at=now_iso, status="in_progress", tags=["personal"])
    storage.create_idea(idea2, "Notes B")
    
    # Run list without filters
    args = DummyArgs(status=None, search=None, tag=None)
    cli.cmd_list(args)
    
    # Assert
    captured = capsys.readouterr()
    assert "Task A" in captured.out
    assert "Task B" in captured.out
    assert "PARKED" in captured.out
    assert "IN_PROGRESS" in captured.out

def test_cli_resume(temp_ideas_root, capsys):
    # Setup data
    now_iso = datetime.now().isoformat()
    idea = Idea(id="2026-06-18-0001", title="Capacity App", created_at=now_iso, updated_at=now_iso, status="parked", tags=["work"])
    storage.create_idea(idea, "Raw notes content goes here.")
    storage.write_summary(idea, "Short summarized info.")
    
    # Run resume (non-interactive)
    args = DummyArgs(id="2026-06-18-0001", interactive=False)
    cli.cmd_resume(args)
    
    # Assert
    captured = capsys.readouterr()
    assert "Capacity App" in captured.out
    assert "2026-06-18-0001" in captured.out
    assert "Short summarized info." in captured.out

def test_cli_update(temp_ideas_root, capsys):
    # Setup data
    now_iso = datetime.now().isoformat()
    idea = Idea(id="2026-06-18-0001", title="Capacity App", created_at=now_iso, updated_at=now_iso, status="parked")
    storage.create_idea(idea, "Raw notes content.")
    
    # Run update
    args = DummyArgs(id="2026-06-18-0001", note="Adding Jira epic links.")
    cli.cmd_update(args)
    
    # Assert
    captured = capsys.readouterr()
    assert "Notes successfully appended" in captured.out
    
    notes = storage.read_notes(idea)
    assert "Adding Jira epic links." in notes

def test_cli_status(temp_ideas_root, capsys):
    # Setup data
    now_iso = datetime.now().isoformat()
    idea = Idea(id="2026-06-18-0001", title="Capacity App", created_at=now_iso, updated_at=now_iso, status="parked")
    storage.create_idea(idea, "Raw notes.")
    
    # Run status change
    args = DummyArgs(id="2026-06-18-0001", status="in_progress")
    cli.cmd_status(args)
    
    # Assert
    loaded = storage.load_idea_by_id("2026-06-18-0001")
    assert loaded.status == "in_progress"
    captured = capsys.readouterr()
    assert "Status of 2026-06-18-0001 changed to 'IN_PROGRESS'" in captured.out

def test_cli_context_payload(temp_ideas_root, capsys):
    # Setup data
    now_iso = datetime.now().isoformat()
    idea = Idea(
        id="2026-06-18-0001", 
        title="Capacity App", 
        created_at=now_iso, 
        updated_at=now_iso, 
        status="parked",
        tags=["work"],
        horizon="this_week",
        source_links=["https://google.com"]
    )
    storage.create_idea(idea, "Need to write a quick CLI client.")
    storage.write_summary(idea, "Summarized context placeholder.")
    
    # Run context
    args = DummyArgs(id="2026-06-18-0001")
    cli.cmd_context(args)
    
    # Assert
    captured = capsys.readouterr()
    assert "AGENT BOOTSTRAP CONTEXT PAYLOAD" in captured.out
    assert "- **Idea ID**: `2026-06-18-0001`" in captured.out
    assert "- **Current Status**: `PARKED`" in captured.out
    assert "Summarized context placeholder." in captured.out
    assert "Need to write a quick CLI client." in captured.out

def test_cli_attach(temp_ideas_root, tmp_path, capsys):
    # Setup data
    now_iso = datetime.now().isoformat()
    idea = Idea(id="2026-06-18-0001", title="Capacity App", created_at=now_iso, updated_at=now_iso, status="parked")
    storage.create_idea(idea, "Raw notes.")
    
    # Create a temp attachment file
    att_file = tmp_path / "mock_spec.txt"
    att_file.write_text("API spec content details.")
    
    # Run attach
    args = DummyArgs(id="2026-06-18-0001", file=str(att_file))
    cli.cmd_attach(args)
    
    # Assert
    loaded = storage.load_idea_by_id("2026-06-18-0001")
    assert len(loaded.attachments) == 1
    assert loaded.attachments[0].filename == "mock_spec.txt"
    
    captured = capsys.readouterr()
    assert "Successfully attached mock_spec.txt" in captured.out
