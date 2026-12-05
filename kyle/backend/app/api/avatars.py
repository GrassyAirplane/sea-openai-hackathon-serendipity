"""Asynchronous avatar jobs for trusted interview servers, using private local storage."""

import hashlib
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

from .team import require

ROOT = "/v1/avatars"
JOB = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
MEDIA = {"image/jpeg", "image/png", "video/webm", "video/mp4", "video/quicktime"}
ASSETS = {
    "avatar.glb": "model/gltf-binary",
    "avatar.blend": "application/octet-stream",
    "preview.png": "image/png",
    "reference.png": "image/png",
}
MAX_BYTES = 64 * 1024 * 1024


class RequestError(ValueError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def save(folder, state):
    tmp = folder / "status.tmp"
    tmp.write_text(json.dumps(state))
    tmp.replace(folder / "status.json")


def remove_outputs(folder):
    for name in (*ASSETS, "upload"):
        (folder / name).unlink(missing_ok=True)


def matches_type(prefix, media):
    if media == "image/jpeg":
        return prefix.startswith(b"\xff\xd8\xff")
    if media == "image/png":
        return prefix.startswith(b"\x89PNG\r\n\x1a\n")
    if media == "video/webm":
        return prefix.startswith(b"\x1aE\xdf\xa3")
    return prefix[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free")


def load_worker():
    from ..avatars.worker import build, config

    return build, config()


class AvatarJobs:
    def __init__(self, root, worker_factory=load_worker):
        self.worker_factory = worker_factory
        self.folder = Path(root)
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="avatar")
        self.slots = threading.BoundedSemaphore(4)
        for folder in self.folder.iterdir():
            if folder.name.startswith("upload-") and folder.is_file():
                folder.unlink()
            elif re.fullmatch(JOB, folder.name) and folder.is_dir():
                state_file = folder / "status.json"
                if not state_file.exists() or json.loads(state_file.read_text())[
                    "status"
                ] in ("queued", "processing"):
                    remove_outputs(folder)
                    state = (
                        json.loads(state_file.read_text())
                        if state_file.exists()
                        else {}
                    )
                    save(
                        folder,
                        dict(
                            state,
                            status="failed",
                            error="The worker restarted. Submit a new job.",
                        ),
                    )

    def start(self, handler):
        from uuid import UUID

        headers = handler.headers
        if headers.get("X-Avatar-Consent") != "openai-portrait":
            raise RequestError(
                "Confirm sharing a portrait with OpenAI to create this avatar.", 400
            )
        key = headers.get("Idempotency-Key", "")
        require(re.fullmatch(JOB, key), "Send a UUIDv4 Idempotency-Key.")
        media = headers.get_content_type()
        if media not in MEDIA:
            raise RequestError("Choose a JPEG, PNG, WebM, MP4 or MOV.", 415)
        length = int(headers.get("Content-Length", "0"))
        if not 0 < length <= MAX_BYTES:
            raise RequestError("Upload a file between 1 byte and 64 MiB.", 413)
        folder = self.folder / str(UUID(key))
        with NamedTemporaryFile(dir=self.folder, prefix="upload-") as temp:
            remaining = length
            digest = hashlib.sha256()
            while remaining:
                chunk = handler.rfile.read(min(remaining, 256 * 1024))
                require(chunk, "Incomplete upload.")
                digest.update(chunk)
                temp.write(chunk)
                remaining -= len(chunk)
            temp.seek(0)
            require(
                matches_type(temp.read(16), media),
                "The file does not match its declared media type.",
            )
            fingerprint = digest.hexdigest()
            if folder.exists():
                state = json.loads((folder / "status.json").read_text())
                if state.get("sha256") != fingerprint or state.get("media") != media:
                    raise RequestError("This job ID belongs to a different input.", 409)
                return self.status(folder)
            try:
                build, settings = self.worker_factory()
            except (ImportError, ValueError) as exc:
                message = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "Install avatar-requirements.txt on Kyle’s backend."
                )
                raise RequestError(message, 503) from None
            if not self.slots.acquire(blocking=False):
                raise RequestError("The avatar queue is full. Try again shortly.", 429)
            try:
                folder.mkdir(mode=0o700)
                os.link(temp.name, folder / "upload")
                state = {"status": "queued", "sha256": fingerprint, "media": media}
                save(folder, state)
                self.executor.submit(self.process, folder, state, build, settings)
            except Exception:
                self.slots.release()
                raise
        return self.status(folder)

    def process(self, folder, state, build, settings):
        try:
            save(folder, dict(state, status="processing"))
            metadata = build(folder, state["media"], settings)
            save(folder, dict(state, status="ready", **metadata))
        except Exception as exc:  # noqa: BLE001 -- every worker failure must complete the job
            remove_outputs(folder)
            message = (
                str(exc)
                if isinstance(exc, ValueError)
                else "Avatar processing failed. Check the input, face models and Blender installation."
            )
            save(folder, dict(state, status="failed", error=message))
        finally:
            self.slots.release()

    def status(self, folder):
        state = json.loads((folder / "status.json").read_text())
        result = {k: v for k, v in state.items() if k not in ("sha256", "media")}
        result.update(id=folder.name, status_url=f"{ROOT}/{folder.name}")
        if state["status"] == "ready":
            result["artifacts"] = {n: f"{ROOT}/{folder.name}/{n}" for n in ASSETS}
        return result

    def route(self, handler):
        path = handler.path.rstrip("/")
        if handler.command == "POST" and path == ROOT:
            return self.start(handler), 202
        match = re.fullmatch(ROOT + "/(" + JOB + r")(?:/([a-z]+\.[a-z]+))?", path)
        if handler.command != "GET" or not match:
            raise LookupError("Unknown avatar route.")
        folder = self.folder / match[1]
        if not (folder / "status.json").is_file():
            raise LookupError("Unknown avatar job.")
        status = self.status(folder)
        name = match[2]
        if not name:
            return status, 200
        if name not in ASSETS or status["status"] != "ready":
            raise LookupError("Avatar artifact unavailable.")
        file = folder / name
        handler.send_response(200)
        handler.send_header("Content-Type", ASSETS[name])
        handler.send_header("Content-Length", str(file.stat().st_size))
        handler.send_header("Cache-Control", "private, no-store")
        handler.send_header("X-Content-Type-Options", "nosniff")
        handler.end_headers()
        from shutil import copyfileobj

        with file.open("rb") as stream:
            copyfileobj(stream, handler.wfile)
        return None
