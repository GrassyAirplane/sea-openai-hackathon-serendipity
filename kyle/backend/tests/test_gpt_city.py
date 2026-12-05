import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest
from copy import deepcopy
from unittest.mock import patch

from app.intake import Intake
from app.llm import CallBudget, ModelError, ResponsesModel


class ScriptedModel:
    name = "test"
    tokens = {"input": 0, "output": 0}

    def __init__(self, budget):
        self.budget = budget
        self.requests = []
        self.closed = False

    def ask(self, task, instruction, context, properties):
        self.budget.reserve()
        self.requests.append((task, deepcopy(context)))
        if task == "destination":
            return dict(destination="kopi", fallback="home")
        if task == "speak":
            return dict(line=f"A coffee together? (line {self.budget.calls})",
                        **({"calendar_action": "none"} if "calendar_action" in properties else {}))
        return dict(partner_evidence=True, a_score=0.7, b_score=0.6, a_line="last",
                    a_reason="Asked to meet again", b_reason="Accepted the invitation")

    def close(self):
        self.closed = True


class GPTRunTests(unittest.TestCase):
    def setUp(self):
        def factory(budget):
            self.model = ScriptedModel(budget)
            return self.model
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.api = Intake(db, factory, runs_root=self.root)

    def run_demo(self, **options):
        payload = dict(engine="gpt", source="demo", resident_ids=["priya", "jin"])
        return self.api.dispatch("POST", "/v1/runs", dict(payload, **options))

    def test_encounter_memory_and_evidence(self):
        result = self.run_demo(ticks=6)
        self.assertEqual(result["llm_calls"], 36)
        self.assertTrue(self.model.closed)
        self.assertEqual(result["events"][-1]["day"], 2)
        scenes = [e["encounters"][0] for e in result["events"]]
        for event, ledger in zip(scenes, result["relationships"][0]["events"]):
            self.assertEqual(len(set(turn["speaker"] for turn in event["turns"])), 2)
            self.assertEqual(ledger["quotes"], [event["turns"][2], event["turns"][1]])
        speeches = [ctx for task, ctx in self.model.requests if task == "speak"]
        self.assertEqual([len(ctx["scene_so_far"]) for ctx in speeches[:3]], [0, 1, 2])
        self.assertEqual(len(speeches[3]["previous_exchange"]), 3)
        self.assertNotEqual(speeches[0]["profile"], speeches[1]["profile"])

    def test_budget_rejected_before_first_call(self):
        with patch.dict(os.environ, {"MAX_LLM_CALLS_PER_RUN": "5"}):
            with self.assertRaisesRegex(ValueError, "limit"):
                self.run_demo()
        self.assertFalse(hasattr(self, "model"))

    def test_accepted_date_changes_both_routines_and_links_to_invitation(self):
        original = ScriptedModel.ask
        def arrange(model, task, instruction, context, properties):
            answer = original(model, task, instruction, context, properties)
            if task == "destination":
                answer["destination"] = "park"
            if task == "speak" and context["day"] == 1 and context["time"] == "09:00":
                options = properties.get("calendar_action", {}).get("enum", [])
                if "invite" in options:
                    answer.update(calendar_action="invite", line="Coffee tomorrow at six?")
                elif "accept" in options:
                    answer.update(calendar_action="accept", line="Yes, see you then.")
            return answer
        with patch.object(ScriptedModel, "ask", arrange):
            result = self.run_demo(ticks=9)
        invitation, = result["events"][0]["calendar_updates"]
        appointment = result["events"][invitation["tick"]-1]
        self.assertEqual(appointment["encounters"][0]["participants"], invitation["participants"])
        self.assertEqual(invitation["source_id"], result["events"][0]["encounters"][0]["id"])
        for agent in appointment["agents"]:
            self.assertEqual(agent["booking"], invitation)
            self.assertEqual((agent["planned_location"], agent["location"]), ("park", "kopi"))

    def test_ordinary_conversation_is_recorded_without_partner_evidence(self):
        original = ScriptedModel.ask

        def neutral(model, task, *args):
            answer = original(model, task, *args)
            if task == "affinity":
                answer["partner_evidence"] = False
            return answer

        with patch.object(ScriptedModel, "ask", neutral):
            result = self.run_demo()
        self.assertTrue(result["events"][0]["encounters"][0]["turns"])
        self.assertEqual(result["graph"], [])
        self.assertEqual(result["matches"], [])

    def test_no_venue_encounter(self):
        with patch.object(ScriptedModel, "ask", return_value={"destination": "home", "fallback": "home"}):
            result = self.run_demo()
        self.assertEqual(result["events"][0]["encounters"], [])
        self.assertEqual(result["matches"], [])

    def test_actual_archive_reconciles_to_response_and_isolated_test_run(self):
        result = self.run_demo(run_type="actual", ticks=6)
        path = self.root / "actual" / result["run_id"]
        read_lines = lambda p: [json.loads(line) for line in p.read_text().splitlines()]
        self.assertTrue(result["retained"])
        self.assertEqual(read_lines(path / "events.jsonl"), result["events"])
        manifest = json.loads((path / "manifest.json").read_text())
        self.assertEqual((manifest["status"], manifest["completed_ticks"], manifest["engine"]),
                         ("completed", 6, "gpt"))
        self.assertEqual(manifest["tokens"], result["tokens"])
        for pid, filename in manifest["chats"].items():
            expected = [(e["id"], e["turns"]) for t in result["events"]
                        for e in t["encounters"] if pid in e["participants"]]
            self.assertEqual([(c["encounter_id"], c["turns"]) for c in read_lines(path / filename)], expected)
        metrics = read_lines(path / "metrics.jsonl")
        self.assertEqual(len(metrics), 6)
        self.assertEqual(metrics[0]["new_eligible_chance_meetings"][0]["pair"], ["jin", "priya"])
        self.assertEqual(metrics[-1]["score_changes"][0]["delta"], result["relationships"][0]["events"][-1]["delta"])
        self.assertEqual(len(read_lines(path / "days.jsonl")), 2)
        test = self.run_demo()
        self.assertTrue((self.root / "test" / test["run_id"] / "events.jsonl").is_file())
        self.assertFalse((self.root / "actual" / test["run_id"]).exists())

    def test_provider_failure_preserves_only_completed_ticks(self):
        original = ScriptedModel.ask
        def fail_second_tick(model, task, *args):
            if model.budget.calls >= 6:
                raise ModelError("Injected provider failure")
            return original(model, task, *args)
        with patch.object(ScriptedModel, "ask", fail_second_tick), self.assertRaises(ModelError) as error:
            self.run_demo(run_type="actual", ticks=2)
        path = self.root / "actual" / error.exception.run_id
        meta = json.loads((path / "manifest.json").read_text())
        self.assertEqual((meta["status"], meta["completed_ticks"]), ("failed", 1))
        self.assertEqual(len((path / "events.jsonl").read_text().splitlines()), 1)
        self.assertFalse((path / "matches.json").exists())

    def test_consent_bound_to_revision_and_prompts(self):
        ids = ["secret-id-a", "secret-id-b"]
        for i, pid in enumerate(ids):
            path = "/v1/profiles/" + pid
            interview = dict(collection_consent=True, name="secret-name", gender=["man","woman"][i],
                             age=30, seeking=[["woman","man"][i]], relationship_goal="life_partner",
                             interests=["hiking"], values=["secret-value"], consent_share=["interests"])
            draft = self.api.dispatch("PUT", path + "/interview", interview)
            confirm = dict(revision=draft["revision"], matching_opt_in=True, openai_opt_in=True)
            self.api.dispatch("POST", path + "/confirm", confirm)
        payload = dict(engine="gpt", resident_ids=ids)
        self.api.run(payload)
        self.assertNotIn("secret", json.dumps(self.model.requests))
        self.assertIn("hiking", json.dumps(self.model.requests))
        self.api.dispatch("PUT", path + "/interview", interview)
        with self.assertRaisesRegex(ValueError, "confirm"):
            self.api.run(payload)
        with self.assertRaisesRegex(ValueError, "revision"):
            self.api.dispatch("POST", path + "/confirm", confirm)

    def test_sdk_request_and_usage(self):
        try:
            import httpx
            from openai import AsyncOpenAI
        except ImportError:
            self.skipTest("Install backend requirements for the SDK transport test")

        def respond(request):
            self.assertEqual(request.url.path, "/v1/responses")
            body = json.loads(request.content)
            self.assertFalse(body["store"])
            self.assertTrue(body["text"]["format"]["strict"])
            return httpx.Response(200, json={
                "id": "resp_test", "status": "completed", "object": "response",
                "model": "gpt-4.1-mini", "output": [{"type": "message", "role": "assistant",
                    "content": [{"type": "output_text", "text": '{"line":"Hello"}', "annotations": []}]}],
                "usage": {"input_tokens": 35, "output_tokens": 8, "total_tokens": 43}
            })

        sdk = AsyncOpenAI(api_key="test", http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}), patch("openai.AsyncOpenAI", return_value=sdk):
            model = ResponsesModel(CallBudget())
            self.addCleanup(model.close)
            self.assertEqual(model.ask("speak", "Speak", {}, {"line": {"type": "string"}}), {"line": "Hello"})
            self.assertEqual(model.tokens, {"input": 35, "output": 8})

    def test_missing_key_is_actionable(self):
        self.api.model_factory = ResponsesModel
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}), self.assertRaises(ModelError) as error:
            self.run_demo()
        self.assertEqual(error.exception.status, 503)
