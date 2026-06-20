from pathlib import Path

from idea_parker import storage
from idea_parker.models import Idea

def is_text_file(file_path: Path) -> bool:
    """Checks if a file is text by trying to read it as UTF-8."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            f.read(1024)  # Read first 1KB to test
        return True
    except (UnicodeDecodeError, OSError):
        return False

def generate_agent_context(idea: Idea) -> str:
    """Compiles the metadata, summary, notes, and text attachments into a single markdown prompt payload."""
    idea_dir = storage.get_idea_dir(idea.id)
    notes_content = storage.read_notes(idea)
    summary_content = storage.read_summary(idea)
    
    # Format metadata
    tags_str = ", ".join(idea.tags) if idea.tags else "None"
    links_str = ", ".join(idea.source_links) if idea.source_links else "None"
    horizon_str = idea.horizon if idea.horizon else "None"
    
    payload = []
    payload.append("================================================================================")
    payload.append("AGENT BOOTSTRAP CONTEXT PAYLOAD")
    payload.append("================================================================================")
    payload.append("")
    payload.append("You are resuming a previously parked development task/idea session.")
    payload.append("Below is the complete state, research, notes, and code attachments captured.")
    payload.append("Please analyze this context and wait for instructions on how to proceed.")
    payload.append("")
    payload.append(f"# Task Context: {idea.title}")
    payload.append("")
    payload.append("## Metadata")
    payload.append(f"- **Idea ID**: `{idea.id}`")
    payload.append(f"- **Title**: {idea.title}")
    payload.append(f"- **Current Status**: `{idea.status.upper()}`")
    payload.append(f"- **Tags**: {tags_str}")
    payload.append(f"- **Horizon/Deadline**: {horizon_str}")
    payload.append(f"- **Reference URLs**: {links_str}")
    payload.append(f"- **Created At**: {idea.created_at}")
    payload.append(f"- **Last Updated**: {idea.updated_at}")
    payload.append("")
    
    payload.append("## Executive Summary")
    if summary_content.strip():
        payload.append(summary_content.strip())
    else:
        payload.append("*No summary has been generated for this idea yet.*")
    payload.append("")
    
    payload.append("## Raw Notes & History")
    if notes_content.strip():
        payload.append(notes_content.strip())
    else:
        payload.append("*No notes recorded.*")
    payload.append("")
    
    # Process attachments
    attachments_dir = idea_dir / "attachments"
    payload.append("## Registered Attachments")
    if not idea.attachments:
        payload.append("*No attachments registered.*")
    else:
        for att in idea.attachments:
            att_path = attachments_dir / att.filename
            if not att_path.exists():
                payload.append(f"- **{att.filename}** *(File missing on local disk)*")
                continue
                
            file_size = att_path.stat().st_size
            payload.append(f"- **{att.filename}** ({file_size} bytes, added {att.added_at})")
            
            # If it's a text file, embed its contents
            if is_text_file(att_path):
                # Try to guess language based on extension for markdown syntax highlighting
                ext = att_path.suffix.lstrip(".").lower()
                lang = ext if ext in ("py", "js", "ts", "json", "md", "html", "css", "yaml", "yml", "sh", "sql", "toml") else ""
                
                try:
                    with open(att_path, "r", encoding="utf-8") as f:
                        file_data = f.read()
                    
                    payload.append("")
                    payload.append(f"  > **Contents of `{att.filename}`**:")
                    payload.append(f"  ```{lang}")
                    payload.append(file_data)
                    payload.append("  ```")
                    payload.append("")
                except Exception as e:
                    payload.append(f"  *(Failed to read file contents: {e})*")
                    
    payload.append("")
    payload.append("================================================================================")
    payload.append("END OF CONTEXT PAYLOAD")
    payload.append("================================================================================")
    
    return "\n".join(payload)
