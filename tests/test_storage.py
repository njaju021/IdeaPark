from datetime import datetime, date
import pytest

from idea_parker import storage
from idea_parker.models import Idea

@pytest.fixture
def temp_ideas_root(tmp_path, monkeypatch):
    """Sets a temporary directory as the IDEA_PARKER_ROOT for tests."""
    ideas_dir = tmp_path / "ideas"
    ideas_dir.mkdir()
    monkeypatch.setenv("IDEA_PARKER_ROOT", str(ideas_dir))
    monkeypatch.setenv("IDEA_PARKER_PROVIDER", "local")
    return ideas_dir

def test_next_idea_id_for_date_empty(temp_ideas_root):
    # Setup
    target_date = date(2026, 6, 18)
    
    # Run
    next_id = storage.next_idea_id_for_date(target_date)
    
    # Assert
    assert next_id == "2026-06-18-0001"

def test_next_idea_id_for_date_increment(temp_ideas_root):
    # Setup
    target_date = date(2026, 6, 18)
    day_dir = temp_ideas_root / "2026-06-18"
    day_dir.mkdir(parents=True)
    (day_dir / "idea-0001").mkdir()
    (day_dir / "idea-0002").mkdir()
    (day_dir / "idea-0005").mkdir() # simulate gap
    
    # Run
    next_id = storage.next_idea_id_for_date(target_date)
    
    # Assert
    assert next_id == "2026-06-18-0006"

def test_create_and_load_idea(temp_ideas_root):
    # Setup
    idea_id = "2026-06-18-0001"
    now_iso = datetime.now().isoformat()
    idea = Idea(
        id=idea_id,
        title="Capacity Planner",
        created_at=now_iso,
        updated_at=now_iso,
        status="parked",
        tags=["work", "planning"],
        horizon="this_week",
        source_links=["https://example.com"]
    )
    
    # Run
    storage.create_idea(idea, "This is the initial notes text.")
    
    # Assert
    loaded = storage.load_idea_by_id(idea_id)
    assert loaded.id == idea_id
    assert loaded.title == "Capacity Planner"
    assert loaded.status == "parked"
    assert loaded.tags == ["work", "planning"]
    assert loaded.horizon == "this_week"
    assert loaded.source_links == ["https://example.com"]
    
    notes_content = storage.read_notes(loaded)
    assert "This is the initial notes text." in notes_content

def test_write_notes_append(temp_ideas_root):
    # Setup
    idea_id = "2026-06-18-0001"
    now_iso = datetime.now().isoformat()
    idea = Idea(
        id=idea_id,
        title="Capacity Planner",
        created_at=now_iso,
        updated_at=now_iso,
        status="parked"
    )
    storage.create_idea(idea, "Initial note.")
    
    # Run
    storage.write_notes(idea, "Appended note content.", mode="append")
    
    # Assert
    notes_content = storage.read_notes(idea)
    assert "Initial note." in notes_content
    assert "Appended note content." in notes_content
    assert "Update:" in notes_content # contains update timestamp header

def test_list_and_filter_ideas(temp_ideas_root):
    # Setup - Create three ideas
    now_iso = datetime.now().isoformat()
    
    idea1 = Idea(id="2026-06-18-0001", title="Task Alpha", created_at=now_iso, updated_at=now_iso, status="parked", tags=["work"])
    storage.create_idea(idea1, "Alpha note details.")
    
    idea2 = Idea(id="2026-06-18-0002", title="Task Beta", created_at=now_iso, updated_at=now_iso, status="in_progress", tags=["personal"])
    storage.create_idea(idea2, "Beta note details.")
    
    idea3 = Idea(id="2026-06-19-0001", title="Task Gamma", created_at=now_iso, updated_at=now_iso, status="parked", tags=["work", "urgent"])
    storage.create_idea(idea3, "Gamma urgent note details.")
    
    # Test: List all (should return sorted descending by ID)
    all_ideas = storage.list_all_ideas()
    assert len(all_ideas) == 3
    assert all_ideas[0].id == "2026-06-19-0001"
    assert all_ideas[1].id == "2026-06-18-0002"
    assert all_ideas[2].id == "2026-06-18-0001"
    
    # Test: Filter by status
    parked = storage.list_all_ideas(filter_status="parked")
    assert len(parked) == 2
    assert {i.id for i in parked} == {"2026-06-18-0001", "2026-06-19-0001"}
    
    # Test: Filter by single tag
    work_tagged = storage.list_all_ideas(tags=["work"])
    assert len(work_tagged) == 2
    assert {i.id for i in work_tagged} == {"2026-06-18-0001", "2026-06-19-0001"}
    
    # Test: Filter by multiple tags
    urgent_work = storage.list_all_ideas(tags=["work", "urgent"])
    assert len(urgent_work) == 1
    assert urgent_work[0].id == "2026-06-19-0001"
    
    # Test: Search text
    search_beta = storage.list_all_ideas(search_text="beta")
    assert len(search_beta) == 1
    assert search_beta[0].title == "Task Beta"
    
    # Test: Search text inside notes
    search_notes = storage.list_all_ideas(search_text="urgent")
    assert len(search_notes) == 1
    assert search_notes[0].id == "2026-06-19-0001"
