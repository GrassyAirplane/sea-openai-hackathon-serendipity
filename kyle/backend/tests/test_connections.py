import base64
import hashlib
import sqlite3
import unittest
from urllib.parse import parse_qs, urlsplit

from app.api.connections import BrowserLinks, Connections, LinkError, PROVIDERS


class AccountLinkTests(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE profiles(id TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO profiles VALUES (?)", [("a",), ("b",)])
        self.db = db
        self.requests = []

        def provider(url, headers, form=None):
            self.requests.append((url, headers, form))
            if form:
                if url == PROVIDERS["instagram"].token:
                    return {"data": [{"user_id": 12345, "access_token": "transient"}]}
                if url == PROVIDERS["threads"].token:
                    return {"user_id": "thread-id", "access_token": "transient"}
                if url == PROVIDERS["tiktok"].token:
                    return {"open_id": "open-id", "access_token": "transient"}
                return {"access_token": "transient", "refresh_token": "discarded"}
            if url == PROVIDERS["spotify"].identity:
                return {"account_id": "stable-id", "display_name": "unused"}
            if url == PROVIDERS["youtube"].identity:
                return {"items": [{"id": "channel"}]}
            if url == PROVIDERS["linkedin"].identity:
                return {"sub": "member"}
            if url == PROVIDERS["x"].identity:
                return {"data": {"id": "x-id"}}
            return {"id": "account"}

        self.links = Connections(db, "https://connections.example", {p: ("client", "secret") for p in PROVIDERS}, provider)
        self.a, self.b = [self.session(pid) for pid in ("a", "b")]

    def session(self, pid):
        invite = self.links.invite(pid)["url"].split("#invite=")[1]
        result = self.links.redeem(invite)
        with self.assertRaises(LinkError):
            self.links.redeem(invite)
        return result

    def start(self, session, name):
        url = self.links.start(session, name)["url"]
        q = parse_qs(urlsplit(url).query)
        self.assertEqual(q["redirect_uri"], [self.links.origin + "/connections/callback/" + name])
        return {"state": q["state"][0], "code": "example"}

    def test_provider_links_are_scoped_and_revocable(self):
        for p in PROVIDERS:
            query = self.start(self.a, p)
            with self.assertRaises(LinkError):
                self.links.finish(self.b, p, query)
            self.assertEqual(self.links.finish(self.a, p, query), "linked")
            with self.assertRaises(LinkError):
                self.links.finish(self.a, p, query)
        self.assertTrue(all(p["linked"] for p in self.links.status("a")))
        self.assertFalse(any(p["linked"] for p in self.links.status("b")))
        report = {p["id"]: p for p in self.links.status("a")}
        self.assertEqual(report["youtube"]["saved"]["account_id"], "channel")
        self.assertGreater(report["youtube"]["saved"]["linked_at"], 0)
        self.assertEqual(report["linkedin"]["requested_scope"], "openid profile")
        for viewer in (None, "b"):
            self.assertTrue(all(p["saved"] is None for p in self.links.status(viewer)))
        rows = self.db.execute("SELECT subject FROM platform_links").fetchall()
        self.assertEqual({r[0] for r in rows}, {"stable-id", "channel", "member", "12345", "thread-id", "open-id", "x-id", "account"})
        inflight = self.start(self.a, "spotify")
        self.links.disconnect(self.a, "spotify")
        with self.assertRaises(LinkError):
            self.links.finish(self.a, "spotify", inflight)
        self.links.forget("a")
        self.assertFalse(any(p["linked"] for p in self.links.status("a")))
        with self.assertRaises(LinkError):
            self.links.participant(self.a)

    def test_direct_browser_session_links_without_an_interview(self):
        browser = BrowserLinks({})
        session = self.links.ticket("session", browser, 3600)
        q = self.start(session, "youtube")
        self.assertEqual(self.links.finish(session, "youtube", q), "linked")
        self.assertTrue(next(p["linked"] for p in self.links.status(browser) if p["id"] == "youtube"))
        self.assertFalse(any(p["linked"] for p in self.links.status(BrowserLinks({}))))
        self.assertFalse(any(p["linked"] for p in self.links.status("a")))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_links").fetchone()[0], 0)
        self.links.disconnect(session, "youtube")
        self.assertFalse(browser.saved)

    def test_cancel_failure_and_missing_setup_do_not_link(self):
        q = self.start(self.a, "youtube")
        self.assertEqual(self.links.finish(self.a, "youtube", dict(q, error="access_denied")), "cancelled")
        self.assertEqual(self.requests, [])
        self.links.transport = lambda url, headers, form=None: {"access_token": "ephemeral"} if form else {"items":[]}
        with self.assertRaises(LinkError):
            self.links.finish(self.a, "youtube", self.start(self.a, "youtube"))
        self.links.config["linkedin"] = ("", "")
        with self.assertRaises(LinkError):
            self.links.start(self.a, "linkedin")
        self.assertFalse(any(p["linked"] for p in self.links.status("a")))

    def test_x_pkce_and_provider_specific_parameters(self):
        def start(name):
            return parse_qs(urlsplit(self.links.start(self.a, name)["url"]).query)

        first, other = start("x"), start("x")
        self.assertNotEqual(first["code_challenge"], other["code_challenge"])
        self.assertEqual(first["code_challenge_method"], ["S256"])
        self.links.finish(self.a, "x", {"state": first["state"][0], "code": "example"})
        _, headers, form = self.requests[0]
        digest = hashlib.sha256(form["code_verifier"].encode()).digest()
        self.assertEqual(first["code_challenge"], [base64.urlsafe_b64encode(digest).rstrip(b"=").decode()])
        self.assertTrue(headers["Authorization"].startswith("Basic "))
        self.assertEqual(start("reddit")["duration"], ["temporary"])
        tiktok = start("tiktok")
        self.assertNotIn("client_id", tiktok)
        self.assertEqual(tiktok["client_key"], ["client"])
        self.links.finish(self.a, "tiktok", {"state": tiktok["state"][0], "code": "example"})
        self.assertEqual(self.requests[-1][2]["client_key"], "client")

    def test_https_setup_is_required_for_meta_and_tiktok(self):
        self.links.origin = "http://127.0.0.1:8767"
        configured = {p["id"] for p in self.links.status("a") if p["configured"]}
        for name in ("instagram", "threads", "facebook", "tiktok"):
            self.assertNotIn(name, configured)
            with self.assertRaises(LinkError):
                self.links.start(self.a, name)
