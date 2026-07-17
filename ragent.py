#!/usr/bin/env python3
"""
ragent - A terminal search agent powered by TinyFish and OpenRouter.
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.text import Text
from rich import box
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style
from dotenv import load_dotenv
from tinyfish_client import TinyFishClient
from openrouter_client import OpenRouterClient, AVAILABLE_MODELS

VERSION = "1.0.0"
WORKSPACE = Path(__file__).parent
console = Console()

COMMANDS = [
    "/help", "/search", "/ask", "/model", "/model list",
    "/attach", "/files", "/read", "/edit",
    "/report", "/export", "/history", "/settings",
    "/clear", "/reset", "/version", "exit", "quit",
]


class CommandCompleter(Completer):
    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        if text.startswith("/"):
            for cmd in COMMANDS:
                if cmd.startswith(text):
                    yield Completion(cmd, start_position=-len(text))


custom_style = Style.from_dict({
    "prompt": "#e040e0 bold",
    "input": "#ffffff",
})


class Ragent:
    def __init__(self):
        self.search_client = None
        self.llm_client = None
        self.history = []
        self.attached_files = []
        self.last_results = []
        self.last_summary = ""
        self.context = ""
        self.current_model = "deepseek/v4-flash:free"

        history_dir = Path.home() / ".ragent"
        history_dir.mkdir(parents=True, exist_ok=True)

        self.session = PromptSession(
            history=FileHistory(str(history_dir / "history")),
            completer=CommandCompleter(),
            style=custom_style,
        )

        self.load_keys()

    def load_keys(self):
        env_path = Path(__file__).parent / ".env"
        load_dotenv(env_path)
        tinyfish_key = os.getenv("TINYFISH_API_KEY")
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        if tinyfish_key:
            self.search_client = TinyFishClient(tinyfish_key)
        if openrouter_key:
            self.llm_client = OpenRouterClient(openrouter_key)

    def banner(self):
        console.print()
        console.print(Panel(
            Text(" ragent ", style="bold white", justify="center"),
            subtitle="[dim]TinyFish Search + OpenRouter LLM[/dim]",
            border_style="bright_magenta",
            box=box.DOUBLE,
        ))
        console.print()

    def status(self):
        model = self.llm_client.get_model_info()["name"] if self.llm_client else "?"
        console.print(
            f"  [dim]model:[/dim] [cyan]{model}[/cyan]  "
            f"[dim]searches:[/dim] [green]{len(self.history)}[/green]  "
            f"[dim]files:[/dim] [yellow]{len(self.attached_files)}[/yellow]"
        )
        console.print()

    def help(self):
        t = Table(show_header=True, header_style="bold cyan", box=box.SIMPLE)
        t.add_column("Command", style="bold white")
        t.add_column("Description", style="dim")
        t.add_row("<any text>", "Smart search (auto-refine)")
        t.add_row("/search <query>", "Explicit web search")
        t.add_row("/ask <question>", "Follow-up question")
        t.add_row("/model", "Switch LLM model")
        t.add_row("/model list", "List available models")
        t.add_row("/attach <file>", "Attach file as context")
        t.add_row("/files", "List attached files")
        t.add_row("/read <file>", "View file")
        t.add_row("/report [name]", "Generate report.txt")
        t.add_row("/history", "Search history")
        t.add_row("/settings", "View settings")
        t.add_row("/clear", "Clear screen")
        t.add_row("/reset", "Reset session")
        t.add_row("exit", "Quit")
        console.print(t)

    def results_table(self, results: list[dict]):
        t = Table(box=box.ROUNDED, border_style="bright_magenta", padding=(0, 1))
        t.add_column("#", style="bold green", width=3)
        t.add_column("Title", style="bold white", max_width=45)
        t.add_column("URL", style="blue", max_width=35)
        t.add_column("Snippet", style="dim", max_width=45)
        for r in results[:7]:
            t.add_row(
                str(r["position"]),
                r["title"][:45],
                r["url"][:35],
                r["snippet"][:120],
            )
        console.print(t)

    def add_msg(self, role, content):
        styles = {"user": "cyan", "assistant": "green", "error": "red", "system": "yellow"}
        style = styles.get(role, "dim")
        console.print(Panel(content, border_style=style, box=box.ROUNDED, padding=(0, 1)))

    def smart(self, user_input):
        if not self.llm_client:
            self.add_msg("error", "API keys not set. Edit .env")
            return
        self.add_msg("user", user_input)
        try:
            action = self.llm_client.decide_action(user_input, bool(self.last_results), bool(self.attached_files))
            t = action.get("action", "search")
            d = action.get("data", user_input)
            if t == "search":
                self.search(d)
            elif t == "followup":
                self.followup(user_input)
            else:
                self.search(user_input)
        except Exception as e:
            self.add_msg("error", str(e))

    def search(self, query):
        if not self.search_client or not self.llm_client:
            self.add_msg("error", "API clients not initialized.")
            return
        try:
            refined = self.llm_client.refine_query(query, self.attached_files)
        except Exception:
            refined = query
        try:
            raw = self.search_client.search(refined)
            results = self.search_client.format_results(raw)
        except Exception as e:
            self.add_msg("error", f"Search failed: {e}")
            return
        if not results:
            self.add_msg("system", "No results found.")
            return
        self.last_results = results
        self.history.append({"query": query, "refined": refined, "results": results, "time": datetime.now().isoformat()})
        self.results_table(results)
        try:
            summary = self.llm_client.summarize_results(query, results)
            self.last_summary = summary
            self.context = f"Last search: {query}"
        except Exception:
            summary = "Summary failed."
        self.add_msg("assistant", summary)

    def followup(self, question):
        if not self.last_results:
            self.add_msg("system", "No previous search. Search first.")
            return
        try:
            answer = self.llm_client.answer_followup(question, self.last_summary, self.context)
        except Exception as e:
            self.add_msg("error", str(e))
            return
        self.add_msg("assistant", answer)

    def model_cmd(self, arg):
        if not self.llm_client:
            self.add_msg("error", "Not initialized.")
            return
        if not arg or arg == "list":
            t = Table(title="Models", box=box.ROUNDED, border_style="cyan")
            t.add_column("ID", style="bold white")
            t.add_column("Name", style="cyan")
            t.add_column("Context", style="green")
            t.add_column("Price", style="yellow")
            for mid, info in AVAILABLE_MODELS.items():
                marker = " *" if mid == self.current_model else ""
                t.add_row(mid + marker, info["name"], info["context"], info["price"])
            console.print(t)
            return
        if arg in AVAILABLE_MODELS:
            self.current_model = arg
            self.llm_client.set_model(arg)
            self.add_msg("system", f"Model: {AVAILABLE_MODELS[arg]['name']}")
        else:
            self.add_msg("error", f"Unknown: {arg}. /model list")

    def attach(self, filepath):
        path = Path(filepath).expanduser().resolve()
        if not path.exists():
            self.add_msg("error", f"Not found: {filepath}")
            return
        try:
            content = path.read_text(errors="replace")
            self.attached_files.append({"name": path.name, "path": str(path), "content": content})
            self.add_msg("system", f"Attached: {path.name} ({len(content)} chars)")
        except Exception as e:
            self.add_msg("error", str(e))

    def files(self):
        if not self.attached_files:
            self.add_msg("system", "No files attached.")
            return
        for i, f in enumerate(self.attached_files, 1):
            console.print(f"  {i}. [bold]{f['name']}[/bold] ({len(f['content'])} chars)")

    def read_file(self, filepath):
        path = Path(filepath).expanduser().resolve()
        if not path.exists():
            self.add_msg("error", f"Not found: {filepath}")
            return
        try:
            content = path.read_text(errors="replace")
            lang = path.suffix.lstrip(".") or "text"
            from rich.syntax import Syntax
            console.print(Panel(Syntax(content, lang, theme="monokai", line_numbers=True), title=path.name, border_style="cyan"))
        except Exception as e:
            self.add_msg("error", str(e))

    def report(self, name):
        if not self.last_results:
            self.add_msg("system", "No results.")
            return
        if not name:
            name = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        elif not name.endswith(".txt"):
            name += ".txt"
        path = WORKSPACE / name
        try:
            content = self.llm_client.generate_report(self.history[-1]["query"], self.last_results, self.last_summary, self.attached_files)
        except Exception:
            content = "Failed."
        path.write_text(content)
        self.add_msg("system", f"Saved: {path}")

    def history_cmd(self):
        if not self.history:
            self.add_msg("system", "No history.")
            return
        for i, h in enumerate(self.history[-10:], 1):
            console.print(f"  [green]{i}.[/green] {h['query']} ({len(h['results'])} results)")

    def settings(self):
        if not self.llm_client:
            self.add_msg("system", "Not initialized.")
            return
        info = self.llm_client.get_model_info()
        console.print(f"  [bold]Model:[/bold] {info['name']} ({self.llm_client.model})")
        console.print(f"  [bold]Context:[/bold] {info['context']}")
        console.print(f"  [bold]Searches:[/bold] {len(self.history)}")
        console.print(f"  [bold]Files:[/bold] {len(self.attached_files)}")

    def run(self):
        self.banner()
        self.status()

        while True:
            try:
                user_input = self.session.prompt("ragent> ").strip()
            except (KeyboardInterrupt, EOFError):
                console.print("\n[dim]Goodbye![/dim]")
                break

            if not user_input:
                continue

            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd in ("exit", "quit", "q"):
                console.print("[dim]Goodbye![/dim]")
                break
            elif cmd == "/help":
                self.help()
            elif cmd == "/clear":
                console.clear()
                self.banner()
                self.status()
            elif cmd == "/reset":
                self.history.clear()
                self.attached_files.clear()
                self.last_results.clear()
                self.add_msg("system", "Reset.")
            elif cmd == "/model":
                self.model_cmd(arg)
            elif cmd == "/search":
                self.search(arg) if arg else self.add_msg("system", "Usage: /search <query>")
            elif cmd == "/ask":
                self.followup(arg) if arg else self.add_msg("system", "Usage: /ask <question>")
            elif cmd == "/attach":
                self.attach(arg) if arg else self.add_msg("system", "Usage: /attach <file>")
            elif cmd == "/files":
                self.files()
            elif cmd == "/read":
                self.read_file(arg) if arg else self.add_msg("system", "Usage: /read <file>")
            elif cmd == "/report":
                self.report(arg if arg else None)
            elif cmd == "/history":
                self.history_cmd()
            elif cmd == "/settings":
                self.settings()
            elif cmd == "/version":
                self.add_msg("system", f"ragent v{VERSION}")
            elif cmd == "/export":
                self.add_msg("system", "Export coming soon.")
            else:
                self.smart(user_input)

            console.print()


def main():
    Ragent().run()


if __name__ == "__main__":
    main()
