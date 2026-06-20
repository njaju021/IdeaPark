import json
import re
from datetime import datetime, date
from pathlib import Path
from typing import List, Optional

from idea_parker.config import get_root_dir
from idea_parker.models import Idea

def get_idea_dir(idea_id: str) -> Path:
    """Computes the directory path for a given idea ID.
    
    ID Format: YYYY-MM-DD-XXXX -> Directory: ROOT/YYYY-MM-DD/idea-XXXX
    """
    if not re.match(r"^\d{4}-\d{2}-\d{2}-\d{4}$", idea_id):
        raise ValueError(f"Invalid Idea ID format: {idea_id}. Expected YYYY-MM-DD-XXXX.")
    
    date_part = idea_id[:10]
    seq_part = idea_id[11:]
    return get_root_dir() / date_part / f"idea-{seq_part}"

def get_today_dir() -> Path:
    """Gets the path to today's day-wise folder."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    return get_root_dir() / today_str

def next_idea_id_for_date(target_date: date) -> str:
    """Scans the directory for the given date and returns the next idea ID."""
    date_str = target_date.strftime("%Y-%m-%d")
    day_dir = get_root_dir() / date_str
    
    if not day_dir.exists():
        return f"{date_str}-0001"
    
    max_seq = 0
    # Search for matching directories "idea-XXXX"
    for path in day_dir.iterdir():
        if path.is_dir() and path.name.startswith("idea-"):
            seq_part = path.name[5:]
            if seq_part.isdigit():
                max_seq = max(max_seq, int(seq_part))
                
    next_seq = max_seq + 1
    return f"{date_str}-{next_seq:04d}"

def create_idea(idea: Idea, initial_notes: str) -> Path:
    """Creates directory, meta.json, notes.md, and empty summary.md for a new idea."""
    idea_dir = get_idea_dir(idea.id)
    idea_dir.mkdir(parents=True, exist_ok=True)
    
    # Create attachments subfolder
    (idea_dir / "attachments").mkdir(parents=True, exist_ok=True)
    
    # Save meta.json
    save_idea(idea)
    
    # Write initial notes
    write_notes(idea, initial_notes, mode="write")
    
    # Touch summary.md
    summary_file = idea_dir / idea.summary_path
    if not summary_file.exists():
        summary_file.touch()
        
    return idea_dir

def load_idea_by_id(idea_id: str) -> Idea:
    """Loads an Idea object from its meta.json using its ID."""
    idea_dir = get_idea_dir(idea_id)
    meta_file = idea_dir / "meta.json"
    
    if not meta_file.exists():
        raise FileNotFoundError(f"Idea with ID {idea_id} not found at {meta_file}.")
        
    with open(meta_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    return Idea.from_dict(data)

def save_idea(idea: Idea) -> None:
    """Serializes the Idea metadata to meta.json."""
    idea_dir = get_idea_dir(idea.id)
    idea_dir.mkdir(parents=True, exist_ok=True)
    meta_file = idea_dir / "meta.json"
    
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(idea.to_dict(), f, indent=2, ensure_ascii=False)

def read_notes(idea: Idea) -> str:
    """Reads the raw content of notes.md."""
    idea_dir = get_idea_dir(idea.id)
    notes_file = idea_dir / idea.notes_path
    
    if not notes_file.exists():
        return ""
        
    with open(notes_file, "r", encoding="utf-8") as f:
        return f.read()

def write_notes(idea: Idea, new_notes: str, mode: str = "append") -> None:
    """Writes or appends to notes.md.
    
    If mode is 'append', a header with the current timestamp is prepended.
    """
    idea_dir = get_idea_dir(idea.id)
    notes_file = idea_dir / idea.notes_path
    
    if mode == "append" and notes_file.exists():
        timestamp_header = f"\n\n## Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        content_to_write = timestamp_header + new_notes.strip()
        with open(notes_file, "a", encoding="utf-8") as f:
            f.write(content_to_write)
    else:
        # If writing fresh or notes.md didn't exist
        header = f"# Notes: {idea.title}\nCreated: {idea.created_at}\n\n"
        content_to_write = header + new_notes.strip()
        with open(notes_file, "w", encoding="utf-8") as f:
            f.write(content_to_write)

def read_summary(idea: Idea) -> str:
    """Reads the content of summary.md."""
    idea_dir = get_idea_dir(idea.id)
    summary_file = idea_dir / idea.summary_path
    
    if not summary_file.exists():
        return ""
        
    with open(summary_file, "r", encoding="utf-8") as f:
        return f.read()

def write_summary(idea: Idea, summary_text: str) -> None:
    """Writes the content of summary.md."""
    idea_dir = get_idea_dir(idea.id)
    summary_file = idea_dir / idea.summary_path
    
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(summary_text)

def list_all_ideas(filter_status: Optional[str] = None, 
                   search_text: Optional[str] = None, 
                   tags: Optional[List[str]] = None) -> List[Idea]:
    """Walks the root directory to find and filter all Idea objects."""
    root = get_root_dir()
    ideas = []
    
    if not root.exists():
        return []
        
    # Walk directory to find YYYY-MM-DD/idea-XXXX/meta.json
    # Matches: root_dir / <date-dir> / <idea-dir> / meta.json
    for date_path in root.iterdir():
        if date_path.is_dir() and re.match(r"^\d{4}-\d{2}-\d{2}$", date_path.name):
            for idea_path in date_path.iterdir():
                if idea_path.is_dir() and idea_path.name.startswith("idea-"):
                    meta_file = idea_path / "meta.json"
                    if meta_file.exists():
                        try:
                            with open(meta_file, "r", encoding="utf-8") as f:
                                data = json.load(f)
                            ideas.append(Idea.from_dict(data))
                        except Exception:
                            # Skip corrupted meta.json files silently or log
                            pass
                            
    # Sort ideas descending by updated_at or id (which corresponds to date)
    ideas.sort(key=lambda x: x.id, reverse=True)
    
    # Filter
    filtered_ideas = []
    for idea in ideas:
        # Filter by status
        if filter_status and idea.status.lower() != filter_status.lower():
            continue
            
        # Filter by tags
        if tags:
            # Check if all filter tags are present in idea.tags
            idea_tags_lower = [t.lower() for t in idea.tags]
            if not all(t.lower() in idea_tags_lower for t in tags):
                continue
                
        # Filter by search_text
        if search_text:
            search_lower = search_text.lower()
            # Check title, id, tags
            title_match = search_lower in idea.title.lower()
            id_match = search_lower in idea.id.lower()
            tag_match = any(search_lower in t.lower() for t in idea.tags)
            
            # Check notes and summary (requires reading files)
            notes_match = False
            summary_match = False
            try:
                notes_content = read_notes(idea)
                notes_match = search_lower in notes_content.lower()
            except Exception:
                pass
                
            try:
                summary_content = read_summary(idea)
                summary_match = search_lower in summary_content.lower()
            except Exception:
                pass
                
            if not (title_match or id_match or tag_match or notes_match or summary_match):
                continue
                
        filtered_ideas.append(idea)
        
    return filtered_ideas
