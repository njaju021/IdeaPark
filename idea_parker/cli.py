import argparse
import sys
from datetime import datetime
from pathlib import Path

from idea_parker import storage, summarizer, attachments, context, config
from idea_parker.models import Idea

# Helper to print colored text if supported, otherwise normal text
def print_color(text: str, color: str = "white", bold: bool = False):
    colors = {
        "red": "\033[91m",
        "green": "\033[92m",
        "yellow": "\033[93m",
        "blue": "\033[94m",
        "magenta": "\033[95m",
        "cyan": "\033[96m",
        "white": "\033[97m",
        "grey": "\033[90m",
    }
    reset = "\033[0m"
    bold_code = "\033[1m" if bold else ""
    
    # Check if stdout is a tty
    if sys.stdout.isatty():
        sys.stdout.write(f"{bold_code}{colors.get(color, '')}{text}{reset}\n")
    else:
        sys.stdout.write(f"{text}\n")
    sys.stdout.flush()

def format_table(rows: list, headers: list) -> str:
    """Formats rows of data into a clean, text-based table."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            widths[i] = max(widths[i], len(str(val)))
            
    header_line = " | ".join(f"{h:<{widths[i]}}" for i, h in enumerate(headers))
    separator = "-+-".join("-" * w for w in widths)
    
    table_lines = [header_line, separator]
    for row in rows:
        table_lines.append(" | ".join(f"{str(val):<{widths[i]}}" for i, val in enumerate(row)))
        
    return "\n".join(table_lines)

def cmd_park(args):
    """Parks a new idea."""
    if not args.title:
        print_color("Error: Title is required to park a new idea.", "red", bold=True)
        sys.exit(1)
        
    today = datetime.now().date()
    idea_id = storage.next_idea_id_for_date(today)
    
    # Process tags
    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []
    
    # Process links
    links = [link_url.strip() for link_url in args.link if link_url.strip()] if args.link else []
    
    now_iso = datetime.now().isoformat()
    
    new_idea = Idea(
        id=idea_id,
        title=args.title,
        created_at=now_iso,
        updated_at=now_iso,
        status="parked",
        tags=tags,
        horizon=args.horizon,
        source_links=links
    )
    
    note_content = args.note if args.note else f"Idea parked: {args.title}"
    
    # Create the idea files
    storage.create_idea(new_idea, note_content)
    print_color(f"Successfully parked new idea. ID: {idea_id}", "green", bold=True)
    
    # Auto-summarize if enabled
    if config.is_auto_summarize_enabled():
        provider = config.get_summarizer_provider()
        print_color(f"Generating summary using provider '{provider}'...", "grey")
        summarizer.summarize_notes_for_idea(new_idea, provider)
        print_color("Summary updated.", "cyan")

def cmd_list(args):
    """Lists ideas with optional filtering and search."""
    tags = [t.strip() for t in args.tag.split(",") if t.strip()] if args.tag else None
    
    ideas = storage.list_all_ideas(
        filter_status=args.status,
        search_text=args.search,
        tags=tags
    )
    
    if not ideas:
        print_color("No ideas found matching filters.", "yellow")
        return
        
    headers = ["ID", "Updated At", "Title", "Status", "Tags"]
    rows = []
    for idea in ideas:
        # Shorten timestamps for display
        date_display = idea.updated_at[:10]
        tags_display = ", ".join(idea.tags)
        status_display = idea.status.upper()
        rows.append([idea.id, date_display, idea.title, status_display, tags_display])
        
    print(format_table(rows, headers))

def cmd_resume(args):
    """Loads and displays an idea, optionally opening an interactive session."""
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    print_idea_details(idea)
    
    if args.interactive:
        run_interactive_loop(idea)

def print_idea_details(idea: Idea):
    """Prints clean metadata and notes summary of an idea."""
    print_color("=" * 60, "cyan")
    print_color(f"Idea: {idea.title} ({idea.id})", "cyan", bold=True)
    print_color("=" * 60, "cyan")
    print(f"Status:      {idea.status.upper()}")
    print(f"Created:     {idea.created_at[:16]}")
    print(f"Updated:     {idea.updated_at[:16]}")
    print(f"Horizon:     {idea.horizon or 'None'}")
    print(f"Tags:        {', '.join(idea.tags) if idea.tags else 'None'}")
    print(f"Links:       {', '.join(idea.source_links) if idea.source_links else 'None'}")
    
    # Print summary if exists
    summary = storage.read_summary(idea)
    if summary.strip():
        print_color("\n--- Executive Summary ---", "yellow", bold=True)
        print(summary.strip())
    else:
        print_color("\n--- Executive Summary ---", "yellow", bold=True)
        print("*(No summary generated yet)*")
        
    # Print attachments if exists
    if idea.attachments:
        print_color("\n--- Attachments ---", "yellow", bold=True)
        for att in idea.attachments:
            print(f"- {att.filename} (added {att.added_at[:16]})")

def cmd_update(args):
    """Appends notes to an idea and updates updated_at timestamp."""
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    if not args.note:
        print_color("Error: --note content is required to update.", "red", bold=True)
        sys.exit(1)
        
    storage.write_notes(idea, args.note, mode="append")
    idea.updated_at = datetime.now().isoformat()
    storage.save_idea(idea)
    print_color(f"Notes successfully appended to {args.id}.", "green")
    
    # Auto-summarize
    if config.is_auto_summarize_enabled():
        provider = config.get_summarizer_provider()
        print_color("Re-generating summary...", "grey")
        summarizer.summarize_notes_for_idea(idea, provider)
        print_color("Summary updated.", "cyan")

def cmd_summarize(args):
    """Triggers notes summarization for an idea."""
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    provider = config.get_summarizer_provider()
    print_color(f"Generating summary for {args.id} via '{provider}'...", "grey")
    summary = summarizer.summarize_notes_for_idea(idea, provider)
    
    print_color("\n--- Generated Summary ---", "yellow", bold=True)
    print(summary)

def cmd_status(args):
    """Changes the status of an idea."""
    allowed_statuses = ["parked", "in_progress", "done", "dropped"]
    if args.status.lower() not in allowed_statuses:
        print_color(f"Error: Invalid status '{args.status}'. Must be one of {allowed_statuses}.", "red", bold=True)
        sys.exit(1)
        
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    idea.status = args.status.lower()
    idea.updated_at = datetime.now().isoformat()
    storage.save_idea(idea)
    print_color(f"Status of {args.id} changed to '{idea.status.upper()}'.", "green")

def cmd_attach(args):
    """Attaches a file to an idea."""
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    file_path = Path(args.file)
    if not file_path.exists():
        print_color(f"Error: Attachment file not found: {args.file}", "red", bold=True)
        sys.exit(1)
        
    print_color(f"Attaching {file_path.name} to {args.id}...", "grey")
    attachments.add_attachment(idea, str(file_path))
    print_color(f"Successfully attached {file_path.name}.", "green")

def cmd_context(args):
    """Generates prompt-ready agent context payload for bootstrap."""
    try:
        idea = storage.load_idea_by_id(args.id)
    except FileNotFoundError as e:
        print_color(str(e), "red", bold=True)
        sys.exit(1)
        
    payload = context.generate_agent_context(idea)
    print(payload)

def run_interactive_loop(idea: Idea):
    """Runs a terminal interactive session loop to modify the loaded idea."""
    provider = config.get_summarizer_provider()
    
    while True:
        print_color("\nInteractive Actions:", "cyan", bold=True)
        print("[U] Update Notes  [S] Re-Summarize  [C] Change Status  [A] Attach File  [P] Print Agent Prompt  [E] Exit")
        
        try:
            choice = input("Select action: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting interactive mode.")
            break
            
        if choice == "e":
            break
            
        elif choice == "u":
            note_content = input("Enter new notes (Ctrl+D to submit, or type below):\n")
            if note_content.strip():
                storage.write_notes(idea, note_content, mode="append")
                idea.updated_at = datetime.now().isoformat()
                storage.save_idea(idea)
                print_color("Notes updated.", "green")
                # Auto-summarize
                if config.is_auto_summarize_enabled():
                    summarizer.summarize_notes_for_idea(idea, provider)
                    print_color("Summary auto-updated.", "cyan")
                    
        elif choice == "s":
            print_color("Summarizing...", "grey")
            summary = summarizer.summarize_notes_for_idea(idea, provider)
            print_color("\n--- Summary ---", "yellow")
            print(summary)
            
        elif choice == "c":
            statuses = ["parked", "in_progress", "done", "dropped"]
            new_status = input(f"Enter status {statuses}: ").strip().lower()
            if new_status in statuses:
                idea.status = new_status
                idea.updated_at = datetime.now().isoformat()
                storage.save_idea(idea)
                print_color(f"Status set to {new_status.upper()}.", "green")
            else:
                print_color("Invalid status.", "red")
                
        elif choice == "a":
            file_path_str = input("Enter absolute or relative path to file: ").strip()
            file_path = Path(file_path_str)
            if file_path.exists():
                attachments.add_attachment(idea, str(file_path))
                print_color("File attached.", "green")
            else:
                print_color("File not found.", "red")
                
        elif choice == "p":
            payload = context.generate_agent_context(idea)
            print("\n" + payload)
            
        else:
            print_color("Invalid choice.", "red")

def main():
    parser = argparse.ArgumentParser(
        description="Idea Parker CLI - capture notes & bootstrap AI agent context."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")
    
    # Subcommand: park
    p_park = subparsers.add_parser("park", help="Park a new idea")
    p_park.add_argument("--title", required=True, help="Title of the idea")
    p_park.add_argument("--tags", help="Comma-separated list of tags")
    p_park.add_argument("--horizon", help="Target horizon (today, this_week, date string)")
    p_park.add_argument("--note", help="Initial note text content")
    p_park.add_argument("--link", action="append", help="Reference URLs (can pass multiple times)")
    
    # Subcommand: list
    p_list = subparsers.add_parser("list", help="List all parked ideas")
    p_list.add_argument("--status", help="Filter by status (parked, in_progress, done, dropped)")
    p_list.add_argument("--search", help="Search string to match titles, notes, or tags")
    p_list.add_argument("--tag", help="Filter by tag (comma-separated list)")
    
    # Subcommand: resume
    p_resume = subparsers.add_parser("resume", help="Resume and view details of a parked idea")
    p_resume.add_argument("--id", required=True, help="Idea ID (e.g. YYYY-MM-DD-0001)")
    p_resume.add_argument("-i", "--interactive", action="store_true", help="Start interactive update session")
    
    # Subcommand: update
    p_update = subparsers.add_parser("update", help="Append new notes to an idea")
    p_update.add_argument("--id", required=True, help="Idea ID")
    p_update.add_argument("--note", required=True, help="Text to append to raw notes")
    
    # Subcommand: summarize
    p_summarize = subparsers.add_parser("summarize", help="Re-generate and save summary")
    p_summarize.add_argument("--id", required=True, help="Idea ID")
    
    # Subcommand: status
    p_status = subparsers.add_parser("status", help="Change status of an idea")
    p_status.add_argument("--id", required=True, help="Idea ID")
    p_status.add_argument("--status", required=True, help="New status (parked, in_progress, done, dropped)")
    
    # Subcommand: attach
    p_attach = subparsers.add_parser("attach", help="Attach a file to an idea")
    p_attach.add_argument("--id", required=True, help="Idea ID")
    p_attach.add_argument("--file", required=True, help="Path to local file to attach")
    
    # Subcommand: context
    p_context = subparsers.add_parser("context", help="Export full context payload for bootstrapping AI agents")
    p_context.add_argument("--id", required=True, help="Idea ID")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(0)
        
    commands_map = {
        "park": cmd_park,
        "list": cmd_list,
        "resume": cmd_resume,
        "update": cmd_update,
        "summarize": cmd_summarize,
        "status": cmd_status,
        "attach": cmd_attach,
        "context": cmd_context,
    }
    
    if args.command in commands_map:
        commands_map[args.command](args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
