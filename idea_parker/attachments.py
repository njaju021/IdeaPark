import shutil
from datetime import datetime
from pathlib import Path
from typing import List

from idea_parker import storage
from idea_parker.models import Idea, Attachment

def add_attachment(idea: Idea, file_path: str) -> Attachment:
    """Copies a file into the idea's attachments directory and registers it in the metadata."""
    original_path = Path(file_path)
    if not original_path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")
        
    idea_dir = storage.get_idea_dir(idea.id)
    attachments_dir = idea_dir / "attachments"
    attachments_dir.mkdir(parents=True, exist_ok=True)
    
    # Safe filename: avoid path traversal, keep alphanumeric + dots + underscores + dashes
    filename = original_path.name
    # Replace unsafe characters
    safe_filename = "".join(c for c in filename if c.isalnum() or c in (".", "_", "-")).strip()
    if not safe_filename:
        safe_filename = "attachment"
        
    # Prevent collision by appending timestamp if file already exists
    dest_path = attachments_dir / safe_filename
    if dest_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        stem = dest_path.stem
        suffix = dest_path.suffix
        safe_filename = f"{stem}_{timestamp}{suffix}"
        dest_path = attachments_dir / safe_filename
        
    # Copy the file
    shutil.copy2(original_path, dest_path)
    
    # Register the attachment
    new_attachment = Attachment(
        filename=safe_filename,
        original_path=str(original_path.resolve()),
        added_at=datetime.now().isoformat()
    )
    
    # Check if already present and replace or append
    idea.attachments.append(new_attachment)
    idea.updated_at = datetime.now().isoformat()
    storage.save_idea(idea)
    
    return new_attachment

def list_attachments(idea: Idea) -> List[Attachment]:
    """Returns the list of attachments registered for this idea."""
    return idea.attachments
