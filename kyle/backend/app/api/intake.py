"""Trusted loopback API for participant-confirmed life-partner profiles."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4

from ..gpt_city import GPTCity
from ..hybrid import run_year
from ..kl_city import KLCity
from ..llm import ModelError, ResponsesModel
from ..profiles import load_personas, parse_personas
from ..run_logs import RUN_TYPES, run_path
from ..season import simulate
from ..worldbox import DATA
from .avatars import AvatarJobs, RequestError
from . import interview as interview_chat
from .connections import Connections, LinkError, handle_page
from .team import agent_context, approved_brief, require, strings


VOICE_FIELDS = ("bio", "humour", "conversation_style", "daily_rhythm")


def clean_interview(payload):
    require(payload.get("collection_consent") is True, "Collection consent required")
    keys = {"name", "age", "gender", "seeking", "relationship_goal", "interests", "values",
            "deal_breakers", "consent_share", "collection_consent", *VOICE_FIELDS}
    require(set(payload) <= keys, "Unexpected interview fields")
    for field in ("name", "gender", "relationship_goal"):
        value = payload.get(field)
        require(isinstance(value, str) and 0 < len(value.strip()) <= 80, f"Invalid {field}")
    require(type(payload.get("age")) is int and 18 <= payload["age"] <= 120, "Adults only")
    require(payload["relationship_goal"] == "life_partner", "Life-partner intent required")
    clean = {k: payload[k] for k in ("name", "age", "gender", "relationship_goal")}
    for field in VOICE_FIELDS:
        value = payload.get(field, "")
        require(isinstance(value, str) and len(value) <= 400, f"Expected up to 400 characters for {field}")
        clean[field] = value.strip()
    for field in ("seeking", "interests", "values", "deal_breakers", "consent_share"):
        clean[field] = strings(payload.get(field, []))
    require(bool(clean["seeking"]), "Explicit seeking preferences required")
    require(set(clean["consent_share"]) <= {"name", "interests", "values", "interview_preferences", *VOICE_FIELDS}, "Unknown sharing field")
    return clean


def make_profile(pid, interview, signals, confirmed, brief=None, context=None):
    profile = dict(dict.fromkeys(VOICE_FIELDS, ""), **interview)
    profile.update(id=pid, is_real_user=True, matching_opt_in=confirmed, answers={}, feedback_notes=[])
    profile["interests"] = list(dict.fromkeys(interview["interests"] + [s for group in signals.values() for s in group]))
    if brief:
        profile["interview_preferences"] = brief["preferences"]
        profile["deal_breakers"] = list(dict.fromkeys(profile["deal_breakers"] + brief["requirements"]))
    if context:
        likes = [f["topic_tag"].split(".", 1)[1].replace("_", " ").replace("-", " ")
                 for f in context["facts"] if f["preference"] == "likes"]
        profile["interests"] = list(dict.fromkeys(profile["interests"] + likes))
    return asdict(parse_personas([profile])[0])


class Intake:
    def __init__(self, db, model_factory=ResponsesModel, *, runs_root=None, origin="http://127.0.0.1:8767"):
        self.db = db
        self.model_factory = model_factory
        self.runs_root = runs_root
        self.connections = Connections(db, origin)
        db.execute("""CREATE TABLE IF NOT EXISTS profiles
            (id TEXT PRIMARY KEY, interview TEXT, signals TEXT NOT NULL, revision TEXT NOT NULL,
             confirmed INTEGER NOT NULL, updated TEXT NOT NULL)""")
        if "openai_opt_in" not in {row[1] for row in db.execute("PRAGMA table_info(profiles)")}:
            with db:
                db.execute("ALTER TABLE profiles ADD COLUMN openai_opt_in INTEGER NOT NULL DEFAULT 0")

        columns = {row[1] for row in db.execute("PRAGMA table_info(profiles)")}
        with db:
            for column in ("zoe_brief", "agent_context"):
                if column not in columns:
                    db.execute(f"ALTER TABLE profiles ADD COLUMN {column} TEXT")

    def dispatch(self, method, path, payload):
        grant = re.fullmatch(r"/v1/profiles/([a-zA-Z0-9_-]{1,64})/connection-link", path)
        if grant and method == "POST":
            return self.connections.invite(grant[1])
        if path == "/v1/interview/chat" and method == "POST":
            return interview_chat.chat(payload)
        if path == "/v1/runs" and method == "POST":
            return self.run(payload)
        replay = re.fullmatch(r"/v1/runs/(test|actual)/([a-f0-9]{32})/(matches|scenes/([A-Za-z0-9_-]{1,100}))", path)
        if method == "GET" and replay:
            run_type, run_id, _, scene_id = replay.groups()
            directory = run_path(run_type, run_id, root=self.runs_root)
            manifest = directory / "manifest.json"
            if not manifest.is_file() or json.loads(manifest.read_text())["status"] != "completed":
                raise LookupError("Completed retained run not found")
            if not scene_id:
                return json.loads((directory / "matches.json").read_text())
            with (directory / "events.jsonl").open() as stream:
                for line in stream:
                    tick = json.loads(line)
                    for event in tick["encounters"]:
                        if event["id"] == scene_id:
                            return dict(day=tick["day"], time=tick["time"], **event)
            raise LookupError("Encounter not found in this run")
        route = re.fullmatch(r"/v1/profiles/([a-zA-Z0-9_-]{1,64})(?:/(interview|signals|confirm|zoe-interview|agent-context))?", path)
        if not route:
            raise LookupError("Unknown endpoint")
        pid, part = route.groups()
        row = self.db.execute("SELECT interview, signals, revision, confirmed, openai_opt_in, zoe_brief, agent_context FROM profiles WHERE id=?",
                              (pid,)).fetchone()
        if not row and not (method == "PUT" and part in ("interview", "zoe-interview")):
            raise LookupError("Unknown profile")
        interview, signals, revision, confirmed, opted_in = (
            (json.loads(row[0]), json.loads(row[1]), *row[2:5]) if row else ({}, {}, "", False, False))
        brief, context = (json.loads(v) if v else None for v in (row[5:] if row else (None, None)))

        def draft():
            return dict(revision=revision, openai_opt_in=bool(opted_in), source_interests=signals,
                        zoe_brief=brief, agent_context=context,
                        profile=make_profile(pid, interview, signals, bool(confirmed), brief, context))

        if method == "GET" and part is None:
            return draft()
        if method == "DELETE" and part is None:
            with self.db:
                self.connections.forget(pid)
                self.db.execute("DELETE FROM profiles WHERE id=?", (pid,))
            return {"deleted": True}
        if method == "PUT" and part == "interview":
            interview = clean_interview(payload)
        elif method == "PUT" and part == "zoe-interview":
            require(set(payload) == {"brief", "participant"} and isinstance(payload["participant"], dict),
                    "Send approved brief and participant-declared matching fields")
            incoming = approved_brief(pid, payload["brief"])
            participant = clean_interview(payload["participant"])
            if brief:
                require(incoming["approvedAt"] >= brief["approvedAt"], "Stale interview approval")
                if incoming["approvedAt"] == brief["approvedAt"]:
                    require(incoming == brief and interview == participant,
                            "Conflicting interview at the same approval timestamp")
                    return draft()
            brief, interview = incoming, participant
        elif method == "PUT" and part == "agent-context":
            incoming = agent_context(pid, payload)
            if context:
                if incoming == context:
                    return draft()
                require(incoming["profile_revision"] > context["profile_revision"] or
                        (incoming["profile_revision"] == context["profile_revision"] and
                         context["agent_active"] and not incoming["agent_active"]),
                        "Stale or conflicting agent projection. Increment profile_revision for changes.")
            context = incoming
        elif method == "PUT" and part == "signals":
            require(set(payload) == {"source", "interests", "collection_consent"} and
                    payload["source"] in ("self_report", "instagram_export") and payload["collection_consent"] is True,
                    "Expected participant-selected interests from self_report or instagram_export")
            signals[payload["source"]] = strings(payload["interests"])
        elif method == "POST" and part == "confirm":
            require(not context or context["agent_active"], "User agent is paused")
            require(payload.get("revision") == revision and payload.get("matching_opt_in") is True,
                    "Confirm the current revision and explicitly opt into partner matching")
            require(type(payload.get("openai_opt_in", False)) is bool, "openai_opt_in must be boolean")
        else:
            raise LookupError("Unknown endpoint")
        confirmed = part == "confirm"
        opted_in = confirmed and payload.get("openai_opt_in", False)
        revision = revision if confirmed else secrets.token_hex(12)
        result = draft()
        with self.db:
            self.db.execute("""INSERT OR REPLACE INTO profiles
                (id, interview, signals, revision, confirmed, updated, openai_opt_in, zoe_brief, agent_context)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (pid, json.dumps(interview), json.dumps(signals), revision, int(confirmed),
                 datetime.now(timezone.utc).isoformat(), int(opted_in),
                 json.dumps(brief) if brief else None, json.dumps(context) if context else None))
        return result

    def run(self, payload):
        engine = payload.get("engine", "offline")
        require(engine in ("offline", "gpt", "hybrid"), "Choose offline, hybrid or gpt")
        run_type = payload.get("run_type", "test")
        require(run_type in RUN_TYPES, "run_type must be test or actual")
        run_id = uuid4().hex
        retained = "run_type" in payload or (engine in ("gpt", "hybrid") and payload.get("source") == "demo")
        with TemporaryDirectory() as tmp:
            directory = run_path(run_type, run_id, root=self.runs_root if retained else Path(tmp))
            try:
                if engine in ("gpt", "hybrid"):
                    result = self.run_gpt(payload, directory, run_type)
                else:
                    result = self.run_offline(payload, directory, run_type, Path(tmp))
            except ModelError as exc:
                if retained and (directory / "manifest.json").is_file():
                    exc.run_id, exc.run_type = run_id, run_type
                raise
        return dict(result, run_id=run_id, run_type=run_type, retained=retained)

    def run_offline(self, payload, directory, run_type, scratch):
        ids = strings(payload.get("resident_ids"))
        require(2 <= len(ids) <= 20 and len(ids) == len(payload["resident_ids"]),
                "Select 2 to 20 distinct confirmed participants")
        days = payload.get("days", 7)
        require(type(days) is int and 1 <= days <= 30, "Choose 1 to 30 days")
        people = []
        for pid in ids:
            record = self.dispatch("GET", "/v1/profiles/" + pid, {})["profile"]
            require(record["matching_opt_in"], "Every selected participant must confirm their current profile")
            people.append(record)
        source = scratch / "profiles.json"
        source.write_text(json.dumps(people))
        world = KLCity(42, personas_path=source)
        simulate(world, directory, days, run_type=run_type)
        result = json.loads((directory / "matches.json").read_text())
        scene_ids = {s["id"] for m in result["matches"] for s in m["scenes"]}
        scenes = {}
        with (directory / "events.jsonl").open() as events:
            for line in events:
                tick = json.loads(line)
                for event in tick["encounters"]:
                    if event["id"] in scene_ids:
                        scenes[event["id"]] = {"turns": event["turns"], "venue": event["venue_id"],
                                               "day": tick["day"], "time": tick["time"]}
        relationships = json.loads((directory / "relationships.json").read_text())
        return dict(result, relationships=relationships, scenes=scenes, days=days,
                    ticks=world.tick, dialogue="simulated")

    def run_gpt(self, payload, directory, run_type):
        hybrid = payload["engine"] == "hybrid"
        allowed = {"engine", "resident_ids", "source", "run_type"} | ({"days", "max_scenes"} if hybrid else {"ticks"})
        require(set(payload) <= allowed, "Allowed run fields: " + ", ".join(sorted(allowed)))
        source = payload.get("source", "intake")
        require(source in ("demo", "intake"), "Choose demo or intake profiles")
        ticks = payload.get("ticks", 1)
        require(type(ticks) is int and ticks > 0, "Select a positive tick count")
        fixtures = load_personas(DATA / "fixtures/npcs.json") if source == "demo" else []
        raw_ids = payload.get("resident_ids", [p.id for p in fixtures])
        ids = strings(raw_ids)
        require(2 <= len(ids) <= 20 and len(ids) == len(raw_ids), "Choose 2 to 20 distinct residents")
        if source == "demo":
            by_id = {p.id: p for p in fixtures}
            require(all(pid in by_id for pid in ids), "Unknown demo resident")
            people = [by_id[pid] for pid in ids]
        else:
            profiles = []
            for pid in ids:
                record = self.dispatch("GET", "/v1/profiles/" + pid, {})
                require(record["openai_opt_in"] and record["profile"]["matching_opt_in"],
                        "Every selected participant must confirm this revision for matching and OpenAI simulation")
                profiles.append(record["profile"])
            people = parse_personas(profiles)
        if hybrid:
            return dict(run_year(people, directory, run_type=run_type, days=payload.get("days", 365),
                                 max_scenes=payload.get("max_scenes", 50), model_factory=self.model_factory),
                        source=source)
        return dict(GPTCity(people).simulate(ticks, self.model_factory, directory=directory, run_type=run_type), source=source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--connections-origin", help="Registered HTTPS origin for the Connections page behind a TLS proxy")
    args = parser.parse_args()
    if args.connections_origin:
        origin = urlsplit(args.connections_origin)
        if (origin.scheme != "https" or not origin.hostname or origin.username is not None
                or origin.password is not None or origin.path not in ("", "/") or origin.query or origin.fragment):
            parser.error("--connections-origin must be an HTTPS origin without a path, credentials, query or fragment")
    os.umask(0o077)
    interview_chat.ensure_env()
    folder = DATA / "private-intake"
    folder.mkdir(mode=0o700, exist_ok=True)
    token_path = folder / "service-token"
    if not token_path.exists():
        with token_path.open("x") as f:
            f.write(secrets.token_urlsafe(36))
    token = token_path.read_text().strip()
    api = Intake(sqlite3.connect(folder / "intake.sqlite"))
    api.db.execute("PRAGMA secure_delete=ON")

    avatar_jobs = AvatarJobs(folder / "avatar-jobs")

    class Handler(BaseHTTPRequestHandler):
        def handle_request(self):
            if self.path.split("?", 1)[0].split("/")[:2] == ["", "connections"]:
                return handle_page(self, api.connections)
            if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()):
                self.send_error(401)
                return
            try:
                if self.path.split("/")[:3] == ["", "v1", "avatars"]:
                    reply = avatar_jobs.route(self)
                    if reply is None:
                        return
                    result, status = reply
                else:
                    payload = {}
                    if self.command in {"POST", "PUT"}:
                        require(self.headers.get_content_type() == "application/json", "Expected application/json")
                        length = int(self.headers.get("Content-Length", "0"))
                        limit = 192 * 1024 if self.path.endswith("/zoe-interview") else 32768
                        require(0 < length <= limit, f"Expected a JSON body up to {limit // 1024} KiB")
                        payload = json.loads(self.rfile.read(length))
                        require(isinstance(payload, dict), "Expected a JSON object")
                    result = api.dispatch(self.command, self.path, payload)
                    status = 200
            except (LinkError, RequestError) as exc:
                result, status = {"error": str(exc)}, exc.status
            except ModelError as exc:
                result, status = {"error": str(exc)}, exc.status
                if hasattr(exc, "run_id"):
                    result.update(run_id=exc.run_id, run_type=exc.run_type, retained=True)
            except (ValueError, LookupError) as exc:
                result, status = {"error": str(exc)}, 404 if isinstance(exc, LookupError) else 400
            body = json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = do_PUT = do_DELETE = handle_request

        def log_message(self, *args):
            pass  # URLs include resident IDs.

    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        api.connections.origin = (args.connections_origin or f"http://127.0.0.1:{server.server_port}").rstrip("/")
        print(f"Intake API: http://127.0.0.1:{server.server_port}/v1", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
