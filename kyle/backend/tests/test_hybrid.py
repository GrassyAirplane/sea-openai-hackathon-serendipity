import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from unittest.mock import patch

from app.hybrid import enrich, run_year
from app.llm import CallBudget, ModelError, ResponsesModel
from app.profiles import load_personas
from app.social import visible_context
from app.worldbox import DATA


class SceneModel:
    name = "fixture"

    def __init__(self, budget):
        self.budget = budget
        self.loop = asyncio.new_event_loop()
        self.tokens = {"input": 0, "output": 0}

    async def ask_async(self, task, instructions, context, fields):
        assert "current_dialogue" not in context
        self.budget.reserve()
        lines = ["Scene line " + str(i) for i in range(6)]
        if "friend_advice" in context:
            lines[0] = "Any advice about " + context["friend_advice"]["subject"] + "?"
            lines[1] = "Ask what they would enjoy."
        return dict(lines=lines, evidence=True,
                    score_a=.5, score_b=.4, cite_a=0, cite_b=1, reason="Replied to the invitation.")

    def close(self):
        self.loop.close()


class HybridTests(unittest.TestCase):
    def test_same_calendar_and_grounded_evidence(self):
        people = load_personas(DATA / "fixtures/npcs.json")
        with TemporaryDirectory() as tmp:
            base, hybrid = (Path(tmp) / k for k in ("base", "hybrid"))
            run_year(people, base, days=16, max_scenes=0)
            result = run_year(people, hybrid, days=16, max_scenes=4, model_factory=SceneModel)
            self.assertGreater(result["gpt_scenes"], 0)
            self.assertLessEqual(result["llm_calls"], 4)
            self.assertEqual(result["ticks"], 80)
            logs = [(p / "events.jsonl").read_text().splitlines() for p in (base, hybrid)]
            self.assertEqual(len(logs[0]), len(logs[1]))
            enriched = 0
            for original, updated in zip(*logs):
                before, after = map(json.loads, (original, updated))
                self.assertEqual([(v["persona_id"], v["location"]) for v in before["agents"]],
                                 [(v["persona_id"], v["location"]) for v in after["agents"]])
                def calendar(tick):
                    return [{k: v for k, v in plan.items() if k != "quotes"} for plan in tick["calendar_updates"]]
                self.assertEqual(calendar(before), calendar(after))
                self.assertEqual(len(before["encounters"]), len(after["encounters"]))
                for a, b in zip(before["encounters"], after["encounters"]):
                    self.assertEqual(a["id"], b["id"])
                    if "gpt_from_turn" in b:
                        enriched += 1
                        start = b["gpt_from_turn"]
                        self.assertEqual(start, 0)
                        self.assertNotEqual(a["turns"][0]["text"], b["turns"][0]["text"])
                        self.assertEqual(len(b["turns"][start:]), 6)
                        if b.get("social_context", {}).get("kind") == "advice":
                            self.assertEqual(b["affinity"], [])
                        else:
                            self.assertEqual(b["affinity"][0]["evidence_turns"], [0, 1])
            self.assertEqual(enriched, result["gpt_scenes"])

    def test_all_dialogue_including_groups_and_no_evidence(self):
        class NeutralModel(SceneModel):
            async def ask_async(self, *args):
                return dict(await super().ask_async(*args), evidence=False)

        people = load_personas(DATA / "fixtures/npcs.json")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "full"
            with self.assertRaisesRegex(ValueError, "No model requests"):
                run_year(people, directory, days=1, max_scenes=1, all_encounters=True,
                         model_factory=lambda _: self.fail("Preflight must run before provider startup"))
            result = run_year(people, directory, days=2, max_scenes=50, all_encounters=True,
                              model_factory=NeutralModel)
            events = [e for line in (directory / "events.jsonl").read_text().splitlines()
                      for e in json.loads(line)["encounters"]]
            self.assertEqual(len(events), result["gpt_scenes"])
            self.assertTrue(any(len(e["participants"]) == 3 for e in events))
            for event in events:
                self.assertEqual(event["gpt_from_turn"], 0)
                self.assertEqual(len(event["turns"]), 6)
                self.assertEqual({t["speaker"] for t in event["turns"]}, set(event["participants"]))
                self.assertEqual(event["affinity"], [])

    def test_friend_advice_reaches_later_encounter_without_scoring_the_absent_person(self):
        people = load_personas(DATA / "fixtures/npcs.json")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "social"
            run_year(people, directory, days=14, max_scenes=0)
            events = {e["id"]: e for line in (directory / "events.jsonl").read_text().splitlines()
                      for e in json.loads(line)["encounters"]}
            notes = [e["social_context"] for e in events.values() if "social_context" in e]
            self.assertTrue(any(n.get("advisor_meeting") for n in notes))
            recalled = [n for n in notes if n["kind"] == "recall"]
            self.assertTrue(recalled)
            for note in recalled:
                source = events[note["source_scene"]]
                self.assertNotIn(note["subject"], source["participants"])
                self.assertEqual(source["affinity"], [])
                self.assertIn({"speaker": note["advisor"], "text": note["quote"]}, source["turns"])
                self.assertIsNone(visible_context(note, note["subject"]))
                self.assertEqual(visible_context(note, note["owner"])["quote"], note["quote"])
            for n in notes:
                if n.get("advisor_meeting"):
                    observed = events[n["advisor_meeting"]["scene"]]
                    self.assertEqual(set(observed["participants"]), {n["advisor"], n["subject"]})
                    self.assertLess(observed["tick"], events[n["source_scene"]]["tick"])

    def test_generated_scene_receives_actual_advice_even_when_scheduled_first(self):
        seen = {}
        class Model(SceneModel):
            async def ask_async(self, task, instructions, context, fields):
                if "remembered_advice" in context:
                    seen.update(context["remembered_advice"])
                return await super().ask_async(task, instructions, context, fields)

        model = Model(CallBudget())
        self.addCleanup(model.close)
        scenes = {"later": dict(speaker_order=list("ABABAB"), remembered_advice={
                    "source_scene": "earlier", "owner": "A", "quote": "Template advice"}),
                  "earlier": dict(speaker_order=list("ABABAB"), friend_advice={"subject": "Jin"})}
        replies, failures = model.loop.run_until_complete(enrich(model, scenes, monotonic() + 5))
        self.assertFalse(failures)
        self.assertEqual(seen["quote"], replies["earlier"]["lines"][1])
        self.assertEqual(seen["quote"], "Ask what they would enjoy.")

    def test_model_deadline_cancels_unfinished_requests(self):
        class SlowModel:
            async def ask_async(self, *args):
                await asyncio.sleep(10)
        start = monotonic()
        self.assertEqual(asyncio.run(enrich(SlowModel(), {"scene": {}}, start + .02))[0], {})
        self.assertLess(monotonic() - start, 1)

    def test_budget_prevents_network_request(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "fixture"}):
            budget = CallBudget()
            budget.usd_limit = .000001
            model = ResponsesModel(budget)
            self.addCleanup(model.close)
            with self.assertRaisesRegex(ModelError, "spending"):
                model.ask("test", "test", {}, {})
            self.assertEqual(budget.calls, 0)
