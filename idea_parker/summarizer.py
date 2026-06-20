import os
import re
import sys
from datetime import datetime
from typing import Dict, Optional

from idea_parker.models import Idea

class Summarizer:
    def summarize(self, text: str, context: Optional[Dict] = None) -> str:
        """Summarizes the given text using the appropriate provider."""
        raise NotImplementedError("Subclasses must implement summarize.")

class LocalExtractiveSummarizer(Summarizer):
    def summarize(self, text: str, context: Optional[Dict] = None) -> str:
        """Performs a rule-based extraction of key elements from the text offline."""
        title = context.get("title", "Untitled Idea") if context else "Untitled Idea"
        status = context.get("status", "unknown") if context else "unknown"
        
        lines = text.splitlines()
        headers = []
        action_items = []
        links = []
        sentences = []
        
        # Regex to match URLs
        url_regex = re.compile(r"https?://[^\s)\]]+")
        
        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue
            
            # Extract headers
            if line_str.startswith("#"):
                # Strip leading hashes
                hdr = line_str.lstrip("#").strip()
                if hdr.lower() != f"notes: {title}".lower():
                    headers.append(hdr)
                continue
                
            # Extract bullet/action items
            if line_str.startswith(("-", "*", "1.", "2.", "3.", "4.", "5.")):
                clean_item = re.sub(r"^[-*\d.\s]+", "", line_str).strip()
                action_items.append(clean_item)
                
            # Check for words like "todo", "action", "next step", "must"
            elif any(k in line_str.lower() for k in ["todo", "action", "next step", "must", "verify", "check"]):
                action_items.append(line_str)
                
            # Find URLs
            found_urls = url_regex.findall(line_str)
            for url in found_urls:
                if url not in links:
                    links.append(url)
                    
            # Gather general text sentences for context (limit to first few paragraphs)
            if not line_str.startswith(("#", "-", "*")) and len(sentences) < 5:
                # Basic sentence splitting by period
                sub_sentences = [s.strip() for s in line_str.split(".") if s.strip()]
                for s in sub_sentences:
                    if len(sentences) < 5:
                        sentences.append(s)
        
        # Build Markdown summary
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        summary = []
        summary.append(f"# Summary: {title}")
        summary.append(f"*Offline Extractive Summary generated on {timestamp}*")
        summary.append(f"\n**Status**: `{status.upper()}`\n")
        
        if headers:
            summary.append("### Key Sections")
            for h in headers[:5]:
                summary.append(f"- {h}")
            summary.append("")
            
        if action_items:
            summary.append("### Action Items & Key Points")
            for item in action_items[:10]:
                summary.append(f"- [ ] {item}")
            summary.append("")
            
        if links:
            summary.append("### Reference Links")
            for link in links:
                summary.append(f"- <{link}>")
            summary.append("")
            
        if sentences:
            summary.append("### Core Context")
            summary.append(" ".join(sentences) + ".")
            summary.append("")
            
        return "\n".join(summary)

class GeminiSummarizer(Summarizer):
    def summarize(self, text: str, context: Optional[Dict] = None) -> str:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set.")
            
        try:
            from google import genai
        except ImportError:
            raise ImportError(
                "The 'google-genai' package is not installed. "
                "Install it using: pip install google-genai"
            )
            
        title = context.get("title", "Untitled Idea") if context else "Untitled Idea"
        status = context.get("status", "unknown") if context else "unknown"
        
        model_name = os.environ.get("IDEA_PARKER_MODEL", "gemini-2.5-flash")
        
        prompt = (
            f"You are helping to summarize an idea context for a local parking lot.\n"
            f"Please summarize the following notes into a concise, actionable snapshot with next steps.\n"
            f"Preserve all technical details, code snippets, reference lists, and links. Avoid vague summaries.\n\n"
            f"Idea Title: {title}\n"
            f"Status: {status}\n\n"
            f"Notes:\n"
            f"{text}\n"
        )
        
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        return response.text

class OpenAISummarizer(Summarizer):
    def summarize(self, text: str, context: Optional[Dict] = None) -> str:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set.")
            
        try:
            import openai
        except ImportError:
            raise ImportError(
                "The 'openai' package is not installed. "
                "Install it using: pip install openai"
            )
            
        title = context.get("title", "Untitled Idea") if context else "Untitled Idea"
        status = context.get("status", "unknown") if context else "unknown"
        
        model_name = os.environ.get("IDEA_PARKER_MODEL", "gpt-4o-mini")
        
        prompt = (
            f"You are helping to summarize an idea context for a local parking lot.\n"
            f"Please summarize the following notes into a concise, actionable snapshot with next steps.\n"
            f"Preserve all technical details, code snippets, reference lists, and links. Avoid vague summaries.\n\n"
            f"Idea Title: {title}\n"
            f"Status: {status}\n\n"
            f"Notes:\n"
            f"{text}\n"
        )
        
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful product manager and technical assistant."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content

class AnthropicSummarizer(Summarizer):
    def summarize(self, text: str, context: Optional[Dict] = None) -> str:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set.")
            
        try:
            import anthropic
        except ImportError:
            raise ImportError(
                "The 'anthropic' package is not installed. "
                "Install it using: pip install anthropic"
            )
            
        title = context.get("title", "Untitled Idea") if context else "Untitled Idea"
        status = context.get("status", "unknown") if context else "unknown"
        
        model_name = os.environ.get("IDEA_PARKER_MODEL", "claude-3-5-haiku-20241022")
        
        prompt = (
            f"Please summarize the following notes into a concise, actionable snapshot with next steps.\n"
            f"Preserve all technical details, code snippets, reference lists, and links.\n\n"
            f"Idea Title: {title}\n"
            f"Status: {status}\n\n"
            f"Notes:\n"
            f"{text}\n"
        )
        
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model_name,
            max_tokens=1000,
            system="You are a helpful product manager and technical assistant.",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        # Handle message content safely
        content = response.content
        if isinstance(content, list) and len(content) > 0:
            return content[0].text
        return str(content)

def get_summarizer(provider: str) -> Summarizer:
    """Factory function to return the selected Summarizer instance."""
    prov = provider.lower()
    if prov == "gemini":
        return GeminiSummarizer()
    elif prov == "openai":
        return OpenAISummarizer()
    elif prov == "anthropic":
        return AnthropicSummarizer()
    else:
        return LocalExtractiveSummarizer()

def summarize_notes_for_idea(idea: Idea, provider: str) -> str:
    """Reads notes from storage, runs the summarizer, writes the summary, and updates metadata."""
    from idea_parker import storage
    
    notes = storage.read_notes(idea)
    if not notes.strip():
        return "No note content to summarize."
        
    summarizer = get_summarizer(provider)
    
    context = {
        "title": idea.title,
        "status": idea.status
    }
    
    try:
        summary_text = summarizer.summarize(notes, context=context)
    except Exception as e:
        print(f"Warning: Summarization via {provider} failed: {e}. Falling back to offline local summary.", file=sys.stderr)
        fallback = LocalExtractiveSummarizer()
        summary_text = fallback.summarize(notes, context=context)
        
    storage.write_summary(idea, summary_text)
    
    # Update idea's updated_at metadata
    idea.updated_at = datetime.now().isoformat()
    storage.save_idea(idea)
    
    return summary_text
