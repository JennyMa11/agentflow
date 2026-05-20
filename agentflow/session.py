"""Session management — create, persist, and load conversation sessions."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agentflow.models import Message, Session


def _now():
    return datetime.now(timezone.utc)


class SessionManager:
    """Manages conversation sessions with JSON file persistence."""

    def __init__(self, storage_dir: str = "~/.agentflow/sessions"):
        self.storage_dir = Path(storage_dir).expanduser().resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _session_path(self, session_id: str) -> Path:
        return self.storage_dir / f"{session_id}.json"

    def create_session(self, title: str = "", workspace_path: str = "") -> Session:
        """Create a new session and persist it."""
        session = Session(title=title or "新会话", workspace_path=workspace_path)
        self.save_session(session)
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Load a session by ID."""
        path = self._session_path(session_id)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return Session.from_dict(data)
        except (json.JSONDecodeError, KeyError):
            return None

    def list_sessions(self) -> list[dict]:
        """List all sessions (metadata only, no messages)."""
        sessions = []
        for path in sorted(self.storage_dir.glob("*.json"), reverse=True):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                sessions.append({
                    "id": data.get("id", path.stem),
                    "title": data.get("title", ""),
                    "workspace_path": data.get("workspace_path", ""),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "message_count": len(data.get("messages", [])),
                })
            except (json.JSONDecodeError, KeyError):
                continue
        sessions.sort(key=lambda s: s.get("updated_at", ""), reverse=True)
        return sessions

    def save_session(self, session: Session) -> None:
        """Persist a session to disk."""
        session.updated_at = _now()
        path = self._session_path(session.id)
        path.write_text(
            json.dumps(session.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    def add_message(self, session_id: str, message: Message) -> Optional[Session]:
        """Add a message to a session and save."""
        session = self.get_session(session_id)
        if not session:
            return None
        session.messages.append(message)
        self.save_session(session)
        return session

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        path = self._session_path(session_id)
        if path.exists():
            path.unlink()
            return True
        return False
