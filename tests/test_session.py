"""Tests for agentflow.session — session persistence."""

import json
from pathlib import Path

from agentflow.models import Message
from agentflow.session import SessionManager


class TestSessionManager:
    def test_create_session(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        session = mgr.create_session(title="Test")
        assert session.title == "Test"
        assert session.id

    def test_save_and_load(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        session = mgr.create_session(title="Save Test")
        session.messages.append(Message(role="user", content="hello"))
        mgr.save_session(session)

        loaded = mgr.get_session(session.id)
        assert loaded is not None
        assert loaded.title == "Save Test"
        assert len(loaded.messages) == 1
        assert loaded.messages[0].content == "hello"

    def test_get_nonexistent_session(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        assert mgr.get_session("nonexistent-id") is None

    def test_list_sessions(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        mgr.create_session(title="Session 1")
        mgr.create_session(title="Session 2")
        mgr.create_session(title="Session 3")

        sessions = mgr.list_sessions()
        assert len(sessions) == 3

    def test_add_message(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        session = mgr.create_session(title="Chat")

        msg = Message(role="user", content="first message")
        updated = mgr.add_message(session.id, msg)

        assert updated is not None
        assert len(updated.messages) == 1

    def test_add_message_to_nonexistent(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        result = mgr.add_message("no-such-id", Message(role="user", content="x"))
        assert result is None

    def test_delete_session(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        session = mgr.create_session(title="To Delete")
        assert mgr.delete_session(session.id) is True
        assert mgr.get_session(session.id) is None

    def test_delete_nonexistent(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        assert mgr.delete_session("nope") is False

    def test_session_file_is_valid_json(self, tmp_dir):
        mgr = SessionManager(str(tmp_dir / "sessions"))
        session = mgr.create_session(title="JSON Check")

        path = tmp_dir / "sessions" / f"{session.id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["title"] == "JSON Check"
        assert "messages" in data

    def test_corrupted_session_file(self, tmp_dir):
        """Corrupted JSON should return None, not crash."""
        sessions_dir = tmp_dir / "sessions"
        sessions_dir.mkdir()
        bad_file = sessions_dir / "bad-session.json"
        bad_file.write_text("{not valid json", encoding="utf-8")

        mgr = SessionManager(str(sessions_dir))
        assert mgr.get_session("bad-session") is None
