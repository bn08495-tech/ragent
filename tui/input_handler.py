import os
from pathlib import Path
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.styles import Style
from rich.console import Console

console = Console()

COMMANDS = [
    "/help", "/model", "/model list", "/search", "/ask", "/refine",
    "/attach", "/files", "/read", "/edit", "/write",
    "/report", "/export",
    "/history", "/sessions", "/resume", "/clear", "/reset", "/compact",
    "/settings", "/context", "exit", "quit",
]


class CommandCompleter(Completer):
    def __init__(self, commands: list[str], file_completer=None):
        self.commands = commands
        self.file_completer = file_completer

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor

        if text.startswith("/"):
            for cmd in self.commands:
                if cmd.startswith(text):
                    yield Completion(cmd, start_position=-len(text))
        elif self.file_completer:
            yield from self.file_completer.get_completions(document, complete_event)


class FileCompleter(Completer):
    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        parts = text.split()

        if len(parts) < 2:
            return

        prefix = parts[-1] if parts[-1] else ""
        base_dir = Path(prefix).parent if prefix else Path(".")
        match = prefix.split("/")[-1] if "/" in prefix else prefix

        try:
            for entry in sorted(base_dir.iterdir()):
                name = entry.name
                if name.startswith(match) or not match:
                    completion = str(entry)
                    if entry.is_dir():
                        completion += "/"
                    yield Completion(
                        completion,
                        start_position=-len(match),
                        display=name + ("/" if entry.is_dir() else ""),
                    )
        except (PermissionError, OSError):
            pass


custom_style = Style.from_dict({
    "prompt": "ansimagenta bold",
    "input": "ansiwhite",
})


class InputHandler:
    def __init__(self, history_dir: Path = None):
        if history_dir is None:
            history_dir = Path.home() / ".ragent"
        history_dir.mkdir(parents=True, exist_ok=True)

        history_path = history_dir / "history"
        file_completer = FileCompleter()
        completer = CommandCompleter(COMMANDS, file_completer)

        bindings = KeyBindings()

        @bindings.add(Keys.ControlH)
        def show_help(event):
            event.app.current_buffer.text = "/help"
            event.app.current_buffer.validate_and_handle()

        @bindings.add(Keys.ControlL)
        def clear_screen(event):
            event.app.renderer.clear()
            event.app.current_buffer.text = ""

        @bindings.add(Keys.ControlS)
        def save_report(event):
            event.app.current_buffer.text = "/report"
            event.app.current_buffer.validate_and_handle()

        @bindings.add(Keys.ControlC)
        def cancel(event):
            event.app.current_buffer.text = ""
            event.app.exit()

        self.session = PromptSession(
            history=FileHistory(str(history_path)),
            completer=completer,
            style=custom_style,
            key_bindings=bindings,
            multiline=False,
            complete_while_typing=True,
        )

    def get_input(self, prompt: str = "ragent> ") -> str:
        try:
            return self.session.prompt(prompt)
        except (KeyboardInterrupt, EOFError):
            return "exit"
