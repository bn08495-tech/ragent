from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.text import Text
from rich.table import Table
from rich import box

console = Console()


class ChatMessage:
    def __init__(self, role: str, content: str, timestamp: datetime = None):
        self.role = role
        self.content = content
        self.timestamp = timestamp or datetime.now()

    def render(self):
        if self.role == "user":
            return self._render_user()
        elif self.role == "assistant":
            return self._render_assistant()
        elif self.role == "system":
            return self._render_system()
        elif self.role == "search":
            return self._render_search()
        elif self.role == "error":
            return self._render_error()

    def _render_user(self):
        time_str = self.timestamp.strftime("%H:%M")
        header = Text(f" You  ", style="bold white on cyan")
        time = Text(f" {time_str} ", style="dim")

        table = Table(show_header=False, box=None, padding=(0, 0))
        table.add_column("header")
        table.add_column("time")
        table.add_row(header, time)

        content = Panel(
            Text(self.content, style="white"),
            border_style="cyan",
            box=box.ROUNDED,
            padding=(0, 1),
        )

        return table, content

    def _render_assistant(self):
        time_str = self.timestamp.strftime("%H:%M")
        header = Text(" Agent ", style="bold white on green")
        time = Text(f" {time_str} ", style="dim")

        table = Table(show_header=False, box=None, padding=(0, 0))
        table.add_column("header")
        table.add_column("time")
        table.add_row(header, time)

        try:
            md = Markdown(self.content)
            content = Panel(
                md,
                border_style="green",
                box=box.ROUNDED,
                padding=(0, 1),
            )
        except Exception:
            content = Panel(
                Text(self.content, style="white"),
                border_style="green",
                box=box.ROUNDED,
                padding=(0, 1),
            )

        return table, content

    def _render_system(self):
        content = Panel(
            Text(self.content, style="yellow"),
            border_style="yellow",
            box=box.ROUNDED,
            padding=(0, 1),
        )
        return content

    def _render_search(self):
        content = Panel(
            Text(self.content, style="cyan"),
            border_style="cyan",
            box=box.ROUNDED,
            title="[bold]Search[/bold]",
            padding=(0, 1),
        )
        return content

    def _render_error(self):
        content = Panel(
            Text(self.content, style="red"),
            border_style="red",
            box=box.ROUNDED,
            title="[bold red]Error[/bold red]",
            padding=(0, 1),
        )
        return content


class ChatRenderer:
    def __init__(self):
        self.messages: list[ChatMessage] = []

    def add_message(self, role: str, content: str):
        msg = ChatMessage(role, content)
        self.messages.append(msg)
        return msg

    def render_last(self):
        if not self.messages:
            return
        msg = self.messages[-1]
        rendered = msg.render()
        if isinstance(rendered, tuple):
            for item in rendered:
                console.print(item)
        else:
            console.print(rendered)

    def render_all(self):
        for msg in self.messages:
            rendered = msg.render()
            if isinstance(rendered, tuple):
                for item in rendered:
                    console.print(item)
            else:
                console.print(rendered)

    def render_results(self, results: list[dict]):
        table = Table(
            show_header=True,
            header_style="bold white on bright_magenta",
            box=box.ROUNDED,
            border_style="bright_magenta",
            padding=(0, 1),
        )
        table.add_column("#", style="bold green", width=3)
        table.add_column("Title", style="bold white", max_width=40)
        table.add_column("Source", style="cyan", max_width=20)
        table.add_column("Snippet", style="dim white", max_width=50)

        for r in results[:7]:
            title = r["title"][:40] + "..." if len(r["title"]) > 40 else r["title"]
            source = r["site_name"][:20] if r.get("site_name") else r["url"][:20]
            snippet = r["snippet"][:150] + "..." if len(r["snippet"]) > 150 else r["snippet"]
            table.add_row(str(r["position"]), title, source, snippet)

        console.print(table)

    def render_sources(self, results: list[dict]):
        console.print()
        console.print("[bold bright_magenta]Sources:[/bold bright_magenta]")
        for i, r in enumerate(results[:5], 1):
            console.print(f"  {i}. [blue]{r['url']}[/blue]")

    def render_summary(self, summary: str):
        console.print()
        console.print(
            Panel(
                Markdown(summary),
                title="[bold bright_magenta]Summary[/bold bright_magenta]",
                border_style="bright_magenta",
                padding=(1, 2),
            )
        )

    def render_diff(self, filename: str, old_content: str, new_content: str):
        old_lines = old_content.splitlines()
        new_lines = new_content.splitlines()

        diff_text = ""
        max_lines = max(len(old_lines), len(new_lines))

        for i in range(max_lines):
            old_line = old_lines[i] if i < len(old_lines) else ""
            new_line = new_lines[i] if i < len(new_lines) else ""

            if old_line != new_line:
                if i < len(old_lines):
                    diff_text += f"- {old_line}\n"
                if i < len(new_lines):
                    diff_text += f"+ {new_line}\n"
            else:
                diff_text += f"  {old_line}\n"

        lang = filename.split(".")[-1] if "." in filename else "diff"
        syntax = Syntax(diff_text, lang, theme="monokai", line_numbers=True)

        console.print(
            Panel(
                syntax,
                title=f"[bold]Changes: {filename}[/bold]",
                border_style="yellow",
                padding=(1, 1),
            )
        )

    def render_file_content(self, filename: str, content: str, line_numbers: bool = True):
        lang = filename.split(".")[-1] if "." in filename else "text"
        syntax = Syntax(content, lang, theme="monokai", line_numbers=line_numbers)

        console.print(
            Panel(
                syntax,
                title=f"[bold]{filename}[/bold]",
                border_style="cyan",
                padding=(1, 1),
            )
        )

    def clear(self):
        self.messages.clear()
