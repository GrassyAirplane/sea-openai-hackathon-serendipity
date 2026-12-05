import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from app.api.import_team import context_payload, interview_payload
from app.api.intake import Intake
from app.hybrid import public_profile
from app.profiles import parse_personas


class TeamIntegrationTests(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.api = Intake(db, runs_root=Path(folder.name))
        self.snapshot = dict(user_id="demo-person-001", revision=3, permissions=dict(agent_active=False),
                             memories=[{"visibility": "private"}], shareable_projection=dict(
                                 user_id="demo-person-001", profile_revision=3, facts=[
                                     dict(topic_tag="interest.mamak", preference="likes", public_evidence_id="public-fact-001")
                                 ]))

    def create(self, pid, gender, seeking):
        record = dict(agentId=pid, approvedAt="2026-12-05T12:00:00Z", summary="Private summary.",
                      requirements=[], preferences=["A relaxed first date"], flexibility=[],
                      unknowns=["Weekday availability"], evidence=[{"excerpt": "private quote"}],
                      selfie="private photo", transcript=["private turn"])
        participant = dict(name=pid, age=29, gender=gender, seeking=[seeking], relationship_goal="life_partner",
                           consent_share=["interests", "interview_preferences"], collection_consent=True)
        _, route, payload = interview_payload(record, participant)
        path = "/v1/profiles/" + pid
        self.api.dispatch("PUT", f"{path}/{route}", payload)
        return path, payload

    def put_context(self, path, revision=3, active=True):
        pid = path.rsplit("/", 1)[-1]
        projection = dict(self.snapshot["shareable_projection"], user_id=pid, profile_revision=revision)
        snapshot = dict(self.snapshot, user_id=pid, revision=revision, shareable_projection=projection,
                        permissions=dict(self.snapshot["permissions"], agent_active=active))
        _, route, body = context_payload(snapshot)
        return self.api.dispatch("PUT", f"{path}/{route}", body)

    def confirm(self, path, draft):
        return self.api.dispatch("POST", path + "/confirm", dict(revision=draft["revision"], matching_opt_in=True))

    def test_both_sources_into_seven_day_match_and_replay(self):
        ids = []
        for pid, gender, seeking in (("demo-a", "woman", "man"), ("demo-b", "man", "woman")):
            path, request = self.create(pid, gender, seeking)
            draft = self.put_context(path)
            current = self.confirm(path, draft)
            self.assertEqual(set(current["agent_context"]["facts"][0]), {"topic_tag","preference","public_evidence_id"})
            public = public_profile(parse_personas([current["profile"]])[0])
            self.assertEqual(public, dict(interests=["mamak"], interview_preferences=["A relaxed first date"]))
            self.assertNotIn("private turn", json.dumps(current))
            self.assertTrue(self.put_context(path)["profile"]["matching_opt_in"])
            self.assertEqual(self.api.dispatch("PUT", path + "/zoe-interview", request)["revision"], current["revision"])
            ids.append(pid)
        result = self.api.dispatch("POST", "/v1/runs", dict(resident_ids=ids, days=7, run_type="test"))
        self.assertEqual(result["ticks"], 35)
        base = "/v1/runs/test/" + result["run_id"]
        match = self.api.dispatch("GET", base + "/matches", {})["matches"][0]
        self.assertEqual(set(match["participants"]), set(ids))
        evidence = match["scenes"][0]
        replay = self.api.dispatch("GET", base + "/scenes/" + evidence["id"], {})
        for quote in evidence["quotes"]:
            self.assertIn(quote, replay["turns"])
        self.assertIn("mamak", json.dumps(replay["turns"]))
        with self.assertRaises(LookupError):
            self.api.dispatch("GET", base + "/scenes/missing", {})

    def test_edits_pause_stale_and_private_payloads(self):
        path, request = self.create("demo-a", "woman", "man")
        confirmed = self.confirm(path, self.put_context(path))
        paused = self.put_context(path, active=False)
        self.assertFalse(paused["profile"]["matching_opt_in"])
        self.assertEqual(paused["profile"]["interests"], [])
        with self.assertRaises(ValueError):
            self.confirm(path, paused)
        with self.assertRaises(ValueError):
            self.put_context(path)
        with self.assertRaises(ValueError):
            self.put_context(path, revision=2)
        self.put_context(path, revision=4)
        with self.assertRaises(ValueError):
            self.confirm(path, confirmed)
        for body in [dict(request, brief=dict(request["brief"], transcript=[])),
                     dict(request, brief=dict(request["brief"], agentId="someone-else"))]:
            with self.assertRaises(ValueError):
                self.api.dispatch("PUT", path + "/zoe-interview", body)
        with self.assertRaises(ValueError):
            self.api.dispatch("PUT", path + "/agent-context", self.snapshot)
        with self.assertRaises(ValueError):
            self.api.dispatch("PUT", path + "/agent-context", {
                "agent_active": True, "shareable_projection": self.snapshot["shareable_projection"]})
