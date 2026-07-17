from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box

console = Console()

VERSION = "1.0.0"


class Header:
    def __init__(self):
        self.title = "ragent"
        self.subtitle = "TinyFish Search + OpenRouter LLM"

    def render(self):
        title = Text(self.title, style="bold white", justify="center")
        subtitle = Text(self.subtitle, style="dim", justify="center")
        version = Text(f"v{VERSION}", style="dim", justify="center")

        table = Table(show_header=False, box=None, padding=(0, 0))
        table.add_column("title", justify="center")
        table.add_row(title)
        table.add_row(subtitle)
        table.add_row(version)

        panel = Panel(
            table,
            border_style="bright_magenta",
            padding=(0, 2),
            box=box.DOUBLE,
        )
        return panel


class StatusBar:
    def __init__(self):
        self.model = "tencent/hy3:free"
        self.searches = 0
        self.files = 0
        self.session = "default"

    def render(self):
        parts = [
            Text(" ragent ", style="bold white on bright_magenta"),
            Text(" │ ", style="dim"),
            Text(f" model: {self.model} ", style="cyan"),
            Text(" │ ", style="dim"),
            Text(f" searches: {self.searches} ", style="green"),
            Text(" │ ", style="dim"),
            Text(f" files: {self.files} ", style="yellow"),
            Text(" │ ", style="dim"),
            Text(f" session: {self.session} ", style="blue"),
            Text(" │ ", style="dim"),
            Text(" Ctrl+H help ", style="dim"),
        ]

        table = Table(show_header=False, box=None, padding=(0, 0))
        for part in parts:
            table.add_column()
        table.add_row(*parts)

        return table


class Footer:
    def __init__(self):
        self.shortcuts = [
            ("Enter", "send"),
            ("Ctrl+C", "quit"),
            ("Ctrl+L", "clear"),
            ("Tab", "autocomplete"),
            ("Up/Down", "history"),
        ]

    def render(self):
        parts = []
        for key, action in self.shortcuts:
            parts.append(Text(f" {key}:{action} ", style="dim"))

        table = Table(show_header=False, box=None, padding=(0, 0))
        for _ in parts:
            table.add_column()
        table.add_row(*parts)

        return table


class HelpPanel:
    COMMANDS = {
        "Search & Query": [
            ("/search <query>", "Explicit web search"),
            ("/ask <question>", "Follow-up question"),
            ("/refine <query>", "See refined query"),
            ("<any text>", "Auto-search (smart mode)"),
        ],
        "File Operations": [
            ("/attach <file>", "Attach file as context"),
            ("/files", "List attached files"),
            ("/read <file>", "View file contents"),
            ("/edit <file>", "AI-assisted editing"),
        ],
        "Reports & Export": [
            ("/report", "Generate report.txt"),
            ("/report <name>", "Named report file"),
            ("/export", "Export session history"),
        ],
        "Session": [
            ("/model", "Switch LLM model"),
            ("/history", "Show search history"),
            ("/sessions", "List saved sessions"),
            ("/resume", "Resume a session"),
            ("/clear", "Clear screen"),
            ("/reset", "Reset session"),
            ("/compact", "Conversation summary"),
        ],
    }

    def render(self):
        sections = []
        for title, cmds in self.COMMANDS.items():
            table = Table(
                title=title,
                show_header=True,
                header_style="bold cyan",
                box=box.SIMPLE,
                padding=(0, 1),
            )
            table.add_column("Command", style="bold white")
            table.add_column("Description", style="dim")
            for cmd, desc in cmds:
                table.add_row(cmd, desc)
            sections.append(table)

        return Columns(sections, equal=False, expand=True)
