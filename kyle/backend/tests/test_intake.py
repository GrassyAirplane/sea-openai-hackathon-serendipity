from dataclasses import replace
import sqlite3
import unittest

from app.intake import Intake
from app.profiles import parse_personas
from app.worldbox import compatible


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.api = Intake(db)
        self.body = dict(collection_consent=True, name="Sample", age=28, gender="woman",
                         seeking=["man"], relationship_goal="life_partner", consent_share=["interests"],
                         interests=["coffee"])

    def profile(self, pid, body):
        path = "/v1/profiles/" + pid
        draft = self.api.dispatch("PUT", path + "/interview", body)
        return self.api.dispatch("POST", path + "/confirm",
                                 dict(revision=draft["revision"], matching_opt_in=True))

    def test_partner_boundary(self):
        a = parse_personas([self.profile("sample-a", self.body)["profile"]])[0]
        b = replace(a, id="sample-b", gender="man", seeking=["woman"])
        self.assertTrue(compatible(a, b))
        for other in [replace(b, matching_opt_in=False), replace(b, age=17),
                      replace(b, relationship_goal="friendship"), replace(b, gender="woman"),
                      replace(b, gender=""), replace(b, seeking=[])]:
            self.assertFalse(compatible(a, other))

    def test_confirmation_and_private_run(self):
        a = self.profile("sample-a", self.body)
        self.profile("sample-b", dict(self.body, gender="man", seeking=["woman"]))
        signals = {"source": "instagram_export", "interests": ["books"], "collection_consent": True}
        draft = self.api.dispatch("PUT", "/v1/profiles/sample-a/signals", signals)
        run = dict(resident_ids=["sample-a", "sample-b"], days=7)
        with self.assertRaises(ValueError):
            self.api.dispatch("POST", "/v1/runs", run)
        with self.assertRaises(ValueError):
            self.api.dispatch("POST", "/v1/profiles/sample-a/confirm",
                              dict(revision=a["revision"], matching_opt_in=True))
        self.api.dispatch("POST", "/v1/profiles/sample-a/confirm",
                          dict(revision=draft["revision"], matching_opt_in=True))
        result = self.api.dispatch("POST", "/v1/runs", run)
        self.assertEqual(result["ticks"], 35)
        self.assertEqual(len(result["matches"]), 1)
        for scene in result["matches"][0]["scenes"]:
            self.assertGreater(scene["delta"], 0)
            self.assertAlmostEqual(scene["after"] - scene["before"], scene["delta"])
            for quote in scene["quotes"]:
                self.assertIn(quote, result["scenes"][scene["id"]]["turns"])
        with self.assertRaises(ValueError):
            self.api.dispatch("PUT", "/v1/profiles/sample-a/signals", dict(signals, source="spotify"))
        self.api.dispatch("DELETE", "/v1/profiles/sample-a", {})
        with self.assertRaises(LookupError):
            self.api.dispatch("POST", "/v1/runs", run)
