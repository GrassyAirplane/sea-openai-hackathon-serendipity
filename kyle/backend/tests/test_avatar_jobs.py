import io
import tempfile
import threading
import unittest
import uuid
from email.message import Message
from pathlib import Path
from types import SimpleNamespace

from app.api.avatars import ASSETS, AvatarJobs, RequestError


class AvatarJobsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.calls = []
        self.finish = threading.Event()
        self.jobs = AvatarJobs(self.temp.name, lambda: (self.build, ()))
        self.addCleanup(self.jobs.executor.shutdown)
        self.addCleanup(self.finish.set)
        self.key = str(uuid.uuid4())

    def build(self, folder, media, settings):
        self.calls.append((folder / "upload").read_bytes())
        self.finish.wait(5)
        (folder / "upload").unlink()
        if media == "video/webm":
            raise ValueError("No clear face.")
        for asset in ASSETS:
            (folder / asset).write_bytes(b"fixture")
        return {"frame_seconds": None, "image_model": "fixture"}

    def request(self, data=b"\xff\xd8\xffphoto", media="image/jpeg", consent=True):
        headers = Message()
        headers["Content-Type"] = media
        headers["Content-Length"] = str(len(data))
        headers["Idempotency-Key"] = self.key
        if consent:
            headers["X-Avatar-Consent"] = "openai-portrait"
        return SimpleNamespace(
            headers=headers, rfile=io.BytesIO(data), path="/v1/avatars", command="POST"
        )

    def test_idempotent_upload_and_private_artifacts(self):
        first, code = self.jobs.route(self.request())
        self.assertEqual(code, 202)
        second, _ = self.jobs.route(self.request())
        self.assertEqual(first["id"], second["id"])
        with self.assertRaises(RequestError) as err:
            self.jobs.route(self.request(b"\xff\xd8\xffother"))
        self.assertEqual(err.exception.status, 409)
        self.finish.set()
        self.jobs.executor.shutdown()
        status, _ = self.jobs.route(
            SimpleNamespace(path=first["status_url"], command="GET")
        )
        self.assertEqual(status["status"], "ready")
        self.assertEqual(set(status["artifacts"]), set(ASSETS))
        self.assertNotIn("sha256", status)
        self.assertEqual(len(self.calls), 1)

    def test_failure_cleans_raw_media_and_exposes_no_artifacts(self):
        self.jobs.route(self.request(b"\x1aE\xdf\xa3video", "video/webm"))
        self.finish.set()
        self.jobs.executor.shutdown()
        folder = Path(self.temp.name) / self.key
        self.assertEqual(self.jobs.status(folder)["status"], "failed")
        self.assertEqual({p.name for p in folder.iterdir()}, {"status.json"})

    def test_rejects_missing_consent_and_mismatched_media(self):
        with self.assertRaises(RequestError):
            self.jobs.route(self.request(consent=False))
        with self.assertRaises(ValueError):
            self.jobs.route(self.request(b"wrong"))
        self.assertEqual(list(Path(self.temp.name).iterdir()), [])
