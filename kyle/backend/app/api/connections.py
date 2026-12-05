"""Participant-scoped OAuth account linking for the local intake service."""

import base64
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import secrets
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Provider:
    authorize: str
    token: str
    identity: str
    scope: str
    subject_path: tuple = ("id",)
    basic_auth: bool = False
    https_only: bool = False


PROVIDERS = {
    "spotify": Provider("https://accounts.spotify.com/authorize", "https://accounts.spotify.com/api/token",
                        "https://api.spotify.com/v1/me", "", ("account_id",), basic_auth=True),
    "youtube": Provider("https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token",
                        "https://www.googleapis.com/youtube/v3/channels?part=id&mine=true&maxResults=1",
                        "https://www.googleapis.com/auth/youtube.readonly", ("items", 0, "id")),
    "linkedin": Provider("https://www.linkedin.com/oauth/v2/authorization", "https://www.linkedin.com/oauth/v2/accessToken",
                         "https://api.linkedin.com/v2/userinfo", "openid profile", ("sub",)),
    "instagram": Provider("https://www.instagram.com/oauth/authorize", "https://api.instagram.com/oauth/access_token",
                          "", "instagram_business_basic", ("user_id",), https_only=True),
    "reddit": Provider("https://www.reddit.com/api/v1/authorize", "https://www.reddit.com/api/v1/access_token",
                       "https://oauth.reddit.com/api/v1/me", "identity", basic_auth=True),
    "x": Provider("https://x.com/i/oauth2/authorize", "https://api.x.com/2/oauth2/token",
                  "https://api.x.com/2/users/me", "tweet.read users.read", ("data", "id"), basic_auth=True),
    "threads": Provider("https://threads.com/oauth/authorize", "https://graph.threads.com/oauth/access_token",
                        "", "threads_basic", ("user_id",), https_only=True),
    "facebook": Provider("https://www.facebook.com/v23.0/dialog/oauth", "https://graph.facebook.com/v23.0/oauth/access_token",
                         "https://graph.facebook.com/v23.0/me?fields=id", "public_profile", https_only=True),
    "tiktok": Provider("https://www.tiktok.com/v2/auth/authorize/", "https://open.tiktokapis.com/v2/oauth/token/",
                       "", "user.info.basic", ("open_id",), https_only=True),
    "discord": Provider("https://discord.com/oauth2/authorize", "https://discord.com/api/v10/oauth2/token",
                        "https://discord.com/api/v10/users/@me", "identify"),
}
ASSETS = Path(__file__).resolve().parents[3] / "frontend"


@dataclass(eq=False)
class BrowserLinks:
    """Links made before an interview belong only to this temporary browser session."""
    saved: dict


class LinkError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def credentials():
    from dotenv import dotenv_values
    env = {**dotenv_values(Path(__file__).resolve().parents[2] / ".env", interpolate=False), **os.environ}
    return {p: (env.get(p.upper() + "_CLIENT_ID"), env.get(p.upper() + "_CLIENT_SECRET")) for p in PROVIDERS}


def request_json(url, headers, form=None):
    data = urlencode(form).encode() if form is not None else None
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=10) as response:
            return json.load(response)
    except (URLError, OSError, ValueError):
        raise LinkError("The platform could not verify the connection. Please try again.", 502) from None


class Connections:
    def __init__(self, db, origin, config=None, transport=request_json):
        self.db, self.origin, self.config = db, origin, config if config is not None else credentials()
        self.transport = transport
        self.tickets = {}
        db.execute("""CREATE TABLE IF NOT EXISTS platform_links
                    (participant TEXT NOT NULL, provider TEXT NOT NULL, subject TEXT NOT NULL,
                     linked_at INTEGER NOT NULL, PRIMARY KEY(participant,provider))""")

    def ticket(self, kind, value, seconds):
        now = time.time()
        self.tickets = {k: v for k, v in self.tickets.items() if v[1] > now}
        raw = secrets.token_urlsafe(32)
        self.tickets[hashlib.sha256(raw.encode()).digest()] = (kind, now + seconds, value)
        return raw

    def read(self, raw, kind, consume=False):
        key = hashlib.sha256(raw.encode()).digest()
        entry = self.tickets.get(key)
        if not entry or entry[0] != kind or entry[1] <= time.time():
            raise LinkError("This link or session has expired.", 401)
        if consume:
            del self.tickets[key]
        return entry[2]

    def invite(self, pid):
        if not self.db.execute("SELECT 1 FROM profiles WHERE id=?", (pid,)).fetchone():
            raise LinkError("Unknown profile", 404)
        return {"url": self.origin + "/connections#invite=" + self.ticket("invite", pid, 900)}

    def redeem(self, raw):
        return self.ticket("session", self.read(raw, "invite", consume=True), 3600)

    def participant(self, session):
        pid = self.read(session, "session")
        if isinstance(pid, BrowserLinks):
            return pid
        if not self.db.execute("SELECT 1 FROM profiles WHERE id=?", (pid,)).fetchone():
            raise LinkError("Profile is no longer available", 401)
        return pid

    def forget(self, pid):
        self.db.execute("DELETE FROM platform_links WHERE participant=?", (pid,))
        self.tickets = {k: v for k, v in self.tickets.items() if not (v[2] == pid or
                        (v[0] == "state" and v[2][0] == pid))}

    def status(self, pid):
        if isinstance(pid, BrowserLinks):
            saved = pid.saved
        else:
            rows = self.db.execute("SELECT provider, subject, linked_at FROM platform_links WHERE participant=?", (pid,))
            saved = {name: {"account_id": subject, "linked_at": when} for name, subject, when in rows}
        return [{"id": name, "configured": self.available(name), "linked": name in saved,
                 "requested_scope": provider.scope, "saved": saved.get(name)}
                for name, provider in PROVIDERS.items()]

    def callback_url(self, name):
        return self.origin + "/connections/callback/" + name

    def available(self, name):
        return all(self.config.get(name, (None, None))) and (
            not PROVIDERS[name].https_only or self.origin.startswith("https://"))

    def start(self, session, name):
        pid = self.participant(session)
        provider = PROVIDERS[name]
        if not self.available(name):
            raise LinkError("Platform connection setup is incomplete.", 503)
        client, _ = self.config[name]
        verifier = secrets.token_urlsafe(48) if name == "x" else None
        # The initiating browser and the provider must both match on return.
        state = self.ticket("state", (pid, session, name, verifier), 600)
        query = dict(response_type="code", redirect_uri=self.callback_url(name), state=state)
        query["client_key" if name == "tiktok" else "client_id"] = client
        if verifier:
            digest = hashlib.sha256(verifier.encode()).digest()
            query.update(code_challenge=base64.urlsafe_b64encode(digest).rstrip(b"=").decode(), code_challenge_method="S256")
        if name == "reddit":
            query["duration"] = "temporary"
        if provider.scope:
            query["scope"] = provider.scope
        return {"url": provider.authorize + "?" + urlencode(query)}

    def finish(self, session, name, query):
        pid = self.participant(session)
        raw_state = query.get("state", "")
        pending = self.read(raw_state, "state")
        if pending[:3] != (pid, session, name):
            raise LinkError("Authorization did not match the requesting session.")
        self.read(raw_state, "state", consume=True)
        if query.get("error") == "access_denied":
            return "cancelled"
        if not query.get("code") or query.get("error"):
            raise LinkError("Platform authorization failed.")
        provider = PROVIDERS[name]
        client, secret = self.config[name]
        form = dict(grant_type="authorization_code", code=query["code"], redirect_uri=self.callback_url(name))
        headers = {"Accept": "application/json"}
        if provider.basic_auth:
            credentials_b64 = base64.b64encode(f"{client}:{secret}".encode()).decode()
            headers["Authorization"] = "Basic " + credentials_b64
        else:
            form["client_key" if name == "tiktok" else "client_id"] = client
            form["client_secret"] = secret
        if name == "x":
            form["code_verifier"] = pending[3]
        identity_headers = {}
        if name == "reddit":
            headers["User-Agent"] = identity_headers["User-Agent"] = "web:serendipity-city:1.0 (account linking)"
        tokens = self.transport(provider.token, headers, form)
        if name == "instagram" and isinstance(tokens, dict) and "data" in tokens:
            entries = tokens["data"]
            tokens = entries[0] if isinstance(entries, list) and len(entries) == 1 else None
        access = tokens.get("access_token") if isinstance(tokens, dict) else None
        if not isinstance(access, str) or not access:
            raise LinkError("Platform did not authorize the connection.", 502)
        subject = tokens
        if provider.identity:
            identity_headers["Authorization"] = "Bearer " + access
            subject = self.transport(provider.identity, identity_headers)
        try:
            for key in provider.subject_path:
                subject = subject[key]
        except (KeyError, IndexError, TypeError):
            subject = None
        if name in {"instagram", "threads"} and type(subject) is int and subject > 0:
            subject = str(subject)
        if not isinstance(subject, str) or not subject:
            raise LinkError("The platform returned no account or channel ID.")
        now = int(time.time())
        if isinstance(pid, BrowserLinks):
            pid.saved[name] = {"account_id": subject, "linked_at": now}
        else:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO platform_links VALUES (?,?,?,?)",
                                (pid, name, subject, now))
        return "linked"

    def disconnect(self, session, name):
        pid = self.participant(session)
        self.tickets = {k: v for k, v in self.tickets.items() if not
                        (v[0] == "state" and v[2][0] == pid and v[2][2] == name)}
        if isinstance(pid, BrowserLinks):
            pid.saved.pop(name, None)
        else:
            with self.db:
                self.db.execute("DELETE FROM platform_links WHERE participant=? AND provider=?", (pid, name))
        return {"linked": False}


def handle_page(handler, links):
    from http.cookies import SimpleCookie, CookieError
    from urllib.parse import parse_qsl, urlsplit

    route = urlsplit(handler.path)
    paths = {"/connections": ("connections.html", "text/html; charset=utf-8"),
             "/connections/style.css": ("connections.css", "text/css"),
             "/connections/authorize": ("authorize.html", "text/html; charset=utf-8"),
             "/connections/authorize.js": ("authorize.js", "text/javascript"),
             "/connections/brands.js": ("brands.js", "text/javascript"),
             "/connections/page.js": ("connections.js", "text/javascript")}
    def send(status, body=b"", mime="application/json", headers=None):
        handler.send_response(status)
        for key, value in (headers or {}).items():
            handler.send_header(key, value)
        handler.send_header("Content-Type", mime)
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Referrer-Policy", "no-referrer")
        handler.send_header("X-Content-Type-Options", "nosniff")
        handler.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        handler.end_headers()
        handler.wfile.write(body)

    # Keep the session cookie and registered callback on the same loopback hostname.
    port = urlsplit(links.origin).port
    if handler.command == "GET" and route.path == "/connections" and handler.headers.get("Host") == f"localhost:{port}":
        return send(302, headers={"Location": links.origin + handler.path})
    cookie = SimpleCookie()
    try:
        cookie.load(handler.headers.get("Cookie", ""))
    except CookieError:
        pass
    session = cookie["sc_links"].value if "sc_links" in cookie else ""
    is_callback = route.path.startswith("/connections/callback/")
    try:
        if route.path in paths and handler.command == "GET":
            filename, mime = paths[route.path]
            return send(200, (ASSETS / filename).read_bytes(), mime)
        if handler.command in ("POST", "DELETE") and handler.headers.get("Origin") != links.origin:
            raise LinkError("Please open your original participant link.", 403)
        if route.path == "/connections/session" and handler.command == "POST":
            length = int(handler.headers.get("Content-Length", 0))
            if not 0 < length < 1024:
                raise LinkError("Invalid invitation")
            data = json.loads(handler.rfile.read(length))
            if data == {}:
                try:
                    links.participant(session)
                    return send(200, b'{}')
                except LinkError:
                    token = links.ticket("session", BrowserLinks({}), 3600)
            elif isinstance(data, dict) and isinstance(data.get("invite"), str):
                token = links.redeem(data["invite"])
            else:
                raise LinkError("Invalid invitation")
            secure = "; Secure" if links.origin.startswith("https://") else ""
            return send(200, b'{}', headers={"Set-Cookie": "sc_links=" + token + "; HttpOnly; SameSite=Lax; Path=/connections; Max-Age=3600" + secure})
        if route.path == "/connections/status" and handler.command == "GET":
            pid = None
            if session:
                try:
                    pid = links.participant(session)
                except LinkError:
                    pass
            return send(200, json.dumps(dict(participant=isinstance(pid, str), temporary=isinstance(pid, BrowserLinks), providers=links.status(pid))).encode())
        name = route.path.rsplit("/", 1)[-1]
        if name not in PROVIDERS:
            raise LinkError("Page not found", 404)
        if is_callback and handler.command == "GET" and route.path == "/connections/callback/" + name:
            result = links.finish(session, name, dict(parse_qsl(route.query)))
            return send(303, headers={"Location": "/connections?result=" + result})
        if route.path == "/connections/link/" + name:
            if handler.command == "POST":
                return send(200, json.dumps(links.start(session, name)).encode())
            if handler.command == "DELETE":
                return send(200, json.dumps(links.disconnect(session, name)).encode())
        raise LinkError("Page not found", 404)
    except ValueError as exc:
        if is_callback:
            return send(303, headers={"Location": "/connections?result=failed"})
        return send(getattr(exc, "status", 400), json.dumps({"error": str(exc)}).encode())
