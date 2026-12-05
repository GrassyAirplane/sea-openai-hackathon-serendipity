import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from app.match import RelationshipGraph
from app.orchestrator import Orchestrator
from app.profiles import load_personas
from app.schemas import Action, Affinity, Encounter, Venue
from app.worldbox import DATA


class CityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = DATA / "fixtures/npcs.json"

    def test_capacity_fallback_and_consent(self):
        people = json.loads(self.fixture.read_text())[:3]
        for person in people:
            person["consent_share"] = []
            person["interests"] = ["private-interest"]
        source = self.root / "intake.json"
        source.write_text(json.dumps(people))
        venues = [Venue("cafe", "Cafe", 2, ["09:00"], []),
                  Venue("park", "Park", 2, ["09:00"], [])]

        def decide(**context):
            context["state"].memory.append("local only")
            return Action("cafe", "park")

        world = Orchestrator(42, decide, source, venues)
        tick = world.run_tick(1)
        seated = [s["persona_id"] for s in tick["agents"] if s["location"] == "cafe"]
        self.assertEqual(len(seated), 2)
        self.assertEqual(sum(s["location"] == "park" for s in tick["agents"]), 1)
        self.assertEqual(len(tick["encounters"]), 1)
        self.assertCountEqual(tick["encounters"][0]["participants"], seated)
        self.assertNotIn("private-interest", json.dumps(tick))
        self.assertNotIn("local only", json.dumps(tick))

    def test_day_is_reproducible_and_evidence_resolves(self):
        path = self.root / "day"
        ticks = list(Orchestrator(42).run_day(path))
        replay = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
        self.assertEqual(ticks, replay)
        self.assertEqual(ticks, list(Orchestrator(42).run_day(self.root / "repeat")))
        self.assertEqual(len(ticks), 6)
        self.assertEqual(ticks[-1]["llm_calls"], 0)
        events = {e["id"]: e for tick in ticks for e in tick["encounters"]}
        graph = json.loads((path / "graph.json").read_text())
        self.assertEqual(graph, ticks[-1]["graph"])
        for edge in graph:
            ids = edge["encounter_ids"]
            self.assertEqual(edge["encounters"], len(set(ids)))
            scores = [s["score"] for eid in ids for s in events[eid]["affinity"]
                      if (s["source"], s["target"]) == (edge["source"], edge["target"])]
            self.assertEqual(len(scores), len(ids))
            self.assertAlmostEqual(edge["mean_affinity"], sum(scores) / len(scores))
        matches = json.loads((path / "matches.json").read_text())["matches"]
        self.assertEqual(len(matches), 2)  # Two disjoint mutually eligible pairs in this fixture.
        paired = [p for match in matches for p in match["participants"]]
        self.assertEqual(len(set(paired)), len(paired))
        for match in matches:
            for eid in match["encounter_ids"]:
                self.assertTrue(set(match["participants"]).issubset(events[eid]["participants"]))

    def test_ranking_uses_weaker_direction_and_flags_unresolved_breakers(self):
        template = load_personas(self.fixture)[0]
        profiles = [replace(template, id=pid, gender="woman" if pid in "ad" else "man",
                            seeking=["man"] if pid in "ad" else ["woman"]) for pid in "abcd"]
        graph = RelationshipGraph()

        def record(a, b, ab, ba, eid):
            event = Encounter(eid, 1, "cafe", [a, b], [], [
                Affinity(a, b, ab, "fixture"), Affinity(b, a, ba, "fixture")
            ])
            graph.record(event)
            graph.record(event)  # Duplicate observations must not inflate the score.

        record("a", "b", 1.0, 0.1, "one-sided")
        record("a", "c", 0.8, 0.7, "first")
        record("a", "c", 0.6, 0.7, "second")
        record("b", "d", 0.9, 0.9, "review")
        profiles[3].deal_breakers = ["smoking"]
        result = graph.shortlist(profiles)
        self.assertEqual(len(result["matches"]), 1)
        pair = result["matches"][0]
        self.assertEqual(pair["participants"], ["a", "c"])
        self.assertAlmostEqual(pair["mutual"], 0.7 * 0.75)
        self.assertEqual(pair["encounter_ids"], ["first", "second"])
        self.assertEqual(result["needs_review"][0]["participants"], ["b", "d"])
        profiles[0].seeking = ["woman"]
        self.assertFalse(graph.shortlist(profiles)["matches"])

    def test_intake_rejects_duplicate_id_and_invalid_field(self):
        row = json.loads(self.fixture.read_text())[0]
        path = self.root / "bad.json"
        for rows in ([row, row], [dict(row, seeking="woman")], [dict(row, consent_share=True)]):
            path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                load_personas(path)
