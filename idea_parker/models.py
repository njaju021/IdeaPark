from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict

@dataclass
class Attachment:
    filename: str            # Stored filename under attachments/
    original_path: str       # Original path on filesystem (for reference)
    added_at: str            # ISO datetime string

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Attachment":
        return cls(
            filename=data["filename"],
            original_path=data["original_path"],
            added_at=data["added_at"]
        )

@dataclass
class Idea:
    id: str                  # e.g., "2026-06-18-0001"
    title: str
    created_at: str          # ISO timestamp
    updated_at: str          # ISO timestamp
    status: str              # "parked" | "in_progress" | "done" | "dropped"
    tags: List[str]          = field(default_factory=list)
    horizon: Optional[str]   = None  # "today" | "this_week" | date string
    source_links: List[str]  = field(default_factory=list)
    notes_path: str          = "notes.md"
    summary_path: str        = "summary.md"
    attachments: List[Attachment] = field(default_factory=list)
    extra: Dict[str, str]    = field(default_factory=dict)

    def to_dict(self) -> dict:
        data = asdict(self)
        # Convert list of attachments to dict representations
        data["attachments"] = [att.to_dict() for att in self.attachments]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Idea":
        attachments = [Attachment.from_dict(att) for att in data.get("attachments", [])]
        return cls(
            id=data["id"],
            title=data["title"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            status=data["status"],
            tags=data.get("tags", []),
            horizon=data.get("horizon"),
            source_links=data.get("source_links", []),
            notes_path=data.get("notes_path", "notes.md"),
            summary_path=data.get("summary_path", "summary.md"),
            attachments=attachments,
            extra=data.get("extra", {})
        )
