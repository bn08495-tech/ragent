import json
from datetime import datetime
from pathlib import Path
from typing import Optional


class SessionManager:
    def __init__(self, base_dir: Path = None):
        if base_dir is None:
            base_dir = Path.home() / ".ragent"
        self.base_dir = base_dir
        self.sessions_dir = base_dir / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.current_session = "default"
        self._ensure_default_session()

    def _ensure_default_session(self):
        path = self.sessions_dir / "default.json"
        if not path.exists():
            self.save_session("default", {
                "name": "default",
                "created": datetime.now().isoformat(),
                "history": [],
                "attached_files": [],
                "settings": {
                    "model": "tencent/hy3:free",
                }
            })

    def save_session(self, name: str, data: dict):
        path = self.sessions_dir / f"{name}.json"
        data["name"] = name
        data["last_modified"] = datetime.now().isoformat()
        path.write_text(json.dumps(data, indent=2, default=str))

    def load_session(self, name: str) -> Optional[dict]:
        path = self.sessions_dir / f"{name}.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def list_sessions(self) -> list[dict]:
        sessions = []
        for path in sorted(self.sessions_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text())
                sessions.append({
                    "name": data.get("name", path.stem),
                    "created": data.get("created", "unknown"),
                    "modified": data.get("last_modified", "unknown"),
                    "searches": len(data.get("history", [])),
                    "files": len(data.get("attached_files", [])),
                })
            except (json.JSONDecodeError, KeyError):
                continue
        return sessions

    def delete_session(self, name: str) -> bool:
        if name == "default":
            return False
        path = self.sessions_dir / f"{name}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def export_session(self, name: str) -> Optional[str]:
        data = self.load_session(name)
        if not data:
            return None

        lines = []
        lines.append("=" * 60)
        lines.append(f"SESSION: {name}")
        lines.append(f"Created: {data.get('created', 'unknown')}")
        lines.append(f"Exported: {datetime.now().isoformat()}")
        lines.append("=" * 60)
        lines.append("")

        history = data.get("history", [])
        for i, entry in enumerate(history, 1):
            lines.append(f"Search #{i}: {entry.get('query', '')}")
            lines.append(f"  Time: {entry.get('time', 'unknown')}")
            lines.append(f"  Refined: {entry.get('refined', '')}")
            results = entry.get("results", [])
            lines.append(f"  Results: {len(results)}")
            for r in results[:3]:
                lines.append(f"    - {r.get('title', '')}")
                lines.append(f"      {r.get('url', '')}")
            lines.append("")

        attached = data.get("attached_files", [])
        if attached:
            lines.append("ATTACHED FILES")
            lines.append("-" * 40)
            for f in attached:
                lines.append(f"  - {f.get('name', '')}: {f.get('path', '')}")

        return "\n".join(lines)

    def get_current_session(self) -> dict:
        return self.load_session(self.current_session) or {}

    def update_current_session(self, data: dict):
        self.save_session(self.current_session, data)
