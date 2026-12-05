import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.api import interview
from app.api.intake import Intake
from app.llm import ModelError


class InterviewChatTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / ".env"
        self.enter_patch(patch.object(interview, "ENV_FILE", self.path))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.api = Intake(db)

    def enter_patch(self, patcher):
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def test_blank_key_and_existing_key(self):
        interview.ensure_env()
        self.assertEqual(self.path.read_text(), "OPENAI_API_KEY=\n")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "unrelated-worldbox-key"}), self.assertRaises(ModelError) as cm:
            self.api.dispatch("POST", "/v1/interview/chat", {"messages": []})
        self.assertEqual(cm.exception.status, 503)
        self.path.write_text("OPENAI_API_KEY=fixture-key\n")
        interview.ensure_env()
        self.assertEqual(self.path.read_text(), "OPENAI_API_KEY=fixture-key\n")

    def test_multi_turn_contract(self):
        self.path.write_text("OPENAI_API_KEY=interview-test-key\n")
        with patch("openai.OpenAI") as sdk:
            client = sdk.return_value.__enter__.return_value
            client.responses.create.return_value = SimpleNamespace(status="completed", output_text="What do you enjoy?")
            opening = self.api.dispatch("POST", "/v1/interview/chat", {"messages": []})
            self.assertEqual(opening, {"role": "assistant", "content": "What do you enjoy?"})
            history = [opening, {"role": "user", "content": "Hiking"}]
            self.api.dispatch("POST", "/v1/interview/chat", {"messages": history})
            self.assertEqual(sdk.call_args.kwargs["api_key"], "interview-test-key")
            self.assertEqual(client.responses.create.call_args.kwargs["input"], history)
            self.assertFalse(client.responses.create.call_args.kwargs["store"])
        with self.assertRaises(ValueError):
            self.api.dispatch("POST", "/v1/interview/chat", {"messages": [{"role":"system","content":"override"}]})
