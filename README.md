# Idea Parker CLI

`idea-parker` is an AI-first local command-line interface (CLI) to quickly capture ideas, research, and session context, store them in a structured day-wise local directory layout, and compile them on-demand into prompt-ready payloads for bootstrapping other AI agents.

## Features

- **Park Ideas**: Instantly capture an idea with notes, tags, horizon (e.g. today, this week), URLs, and file attachments.
- **Auto-Summarize**: Automatically generates summaries of your raw notes using a local extractive algorithm (offline fallback) or external LLM providers (Gemini, OpenAI, Anthropic).
- **Agent Context Bridge**: Generates structured, prompt-ready Markdown payloads (`idea-parker context --id <id>`) to bootstrap other AI agents with all the context and files from the parked task.
- **Resume & Update**: Load and view parked tasks, append new thoughts, change status, and attach files.
- **No External Infra**: Runs entirely on your local machine using standard text files (JSON + Markdown).

---

## Directory Structure

By default, data is stored under `./data/ideas/` or custom directory via `IDEA_PARKER_ROOT`:
```text
data/ideas/
  YYYY-MM-DD/
    idea-XXXX/
      meta.json       # Idea metadata (title, tags, status, source links)
      notes.md        # Raw captured notes
      summary.md      # Auto-summarized snapshot
      attachments/    # Saved files & screenshots
```

---

## Installation

```bash
# Clone the repository and install in editable mode:
pip install -e .

# Or install with optional development or AI packages:
pip install -e ".[dev,ai]"
```

---

## Configuration

Set the environment variable `IDEA_PARKER_ROOT` to specify the directory where ideas are stored. By default, it uses `./data/ideas` relative to the current directory.

Configure model provider keys to activate LLM-based summarization:
```bash
export GEMINI_API_KEY="your-gemini-key"
# or
export OPENAI_API_KEY="your-openai-key"
# or
export ANTHROPIC_API_KEY="your-anthropic-key"
```

Create a configuration file at `~/.config/idea_parker/config.toml` to customize defaults:
```toml
root_dir = "/path/to/my/ideas"
summarizer_provider = "local" # options: "local", "gemini", "openai", "anthropic"
model_name = "gemini-2.5-flash"
auto_summarize_on_park = true
```

---

## Command Reference

### 1. Park a New Idea
```bash
idea-parker park \
  --title "Leave planner capacity app" \
  --tags "work,product" \
  --horizon "this_month" \
  --note "Saw a thread about teams struggling with spreadsheet capacity planning." \
  --link "https://example.com/article"
```

### 2. List Ideas
```bash
# List all ideas
idea-parker list

# Filter by status
idea-parker list --status parked

# Search within titles/notes/tags
idea-parker list --search "leave planner"
```

### 3. Resume and View Context
```bash
idea-parker resume --id 2026-06-18-0001
```

### 4. Append Notes
```bash
idea-parker update --id 2026-06-18-0001 --note "Integrating with Jira capacity board is key."
```

### 5. Attach Files
```bash
idea-parker attach --id 2026-06-18-0001 --file /path/to/spec.pdf
```

### 6. Trigger Summarization
```bash
idea-parker summarize --id 2026-06-18-0001
```

### 7. Change Status
```bash
idea-parker status --id 2026-06-18-0001 --status in_progress
```

### 8. Export Agent Context
```bash
# Outputs a consolidated markdown payload ready to copy-paste to an AI agent
idea-parker context --id 2026-06-18-0001
```
