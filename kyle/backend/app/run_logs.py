"""Run namespaces and per-tick simulation journals."""

import json
import re
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from time import monotonic

from .worldbox import DATA, compatible
from .social import visible_context


RUN_TYPES = ("test", "actual")


def run_path(run_type, run_id, *, root=None, replay=False):
    if run_type not in RUN_TYPES:
        raise ValueError("run_type must be test or actual")
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("Expected a single run directory name")
    root = DATA / "runs" if root is None else root
    path = root / run_type / run_id
    if replay and run_type == "test" and not path.exists() and (root / run_id / "events.jsonl").is_file():
        return root / run_id
    return path


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def append_line(stream, data):
    stream.write(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n")
    stream.flush()


class RunLog:
    def __init__(self, directory, world, run_type, engine, requested_ticks, files):
        self.directory = directory
        self.world = world
        self.started = world.budget.started
        self.events = files.enter_context((directory / "events.jsonl").open("x", encoding="utf-8"))
        self.metrics = files.enter_context((directory / "metrics.jsonl").open("x", encoding="utf-8"))
        self.chats = {}
        locations = {}
        (directory / "chats").mkdir()
        for index, person in enumerate(world.people, 1):
            slug = re.sub(r"[^A-Za-z0-9_-]", "_", person.id)[:64]
            path = Path("chats") / f"{index:02d}-{slug}.jsonl"
            locations[person.id] = str(path)
            self.chats[person.id] = files.enter_context((directory / path).open("x", encoding="utf-8"))
        self.eligible = {tuple(sorted((a.id,b.id))) for a,b in combinations(world.people, 2)
                         if compatible(a,b) and not (a.deal_breakers or b.deal_breakers)}
        self.met = set()
        self.manifest = dict(run_id=directory.name, run_type=run_type, engine=engine,
                             profile_source="intake" if any(p.is_real_user for p in world.people) else "synthetic",
                             seed=world.seed, requested_ticks=requested_ticks, completed_ticks=0, chats=locations,
                             started_at=datetime.now(timezone.utc).isoformat(), status="running")
        self.save_manifest()

    def save_manifest(self):
        write_json(self.directory / "manifest.json", self.manifest)

    def tick(self, tick):
        append_line(self.events, tick)
        changes = []
        discoveries = []
        bookings = {tuple(sorted(a["booking"]["participants"])) for a in tick["agents"] if a.get("booking")}
        planned = 0
        stamp = dict(day=tick.get("day", 1), time=tick["time"], tick=tick["tick"])
        for event in tick["encounters"]:
            party = tuple(sorted(event["participants"]))
            planned += int(party in bookings)
            conversation = dict(stamp, encounter_id=event["id"], venue=event["venue_id"],
                                participants=event["participants"], turns=event["turns"])
            if "gpt_from_turn" in event:
                conversation["gpt_from_turn"] = event["gpt_from_turn"]
            for pid in event["participants"]:
                cue = visible_context(event.get("social_context"), pid)
                append_line(self.chats[pid], dict(conversation, social_context=cue) if cue else conversation)
            for pair in combinations(sorted(event["participants"]), 2):
                if party not in bookings and pair in self.eligible and pair not in self.met:
                    discoveries.append(dict(pair=pair, encounter_id=event["id"]))
                self.met.add(pair)
                timeline = self.world.graph.timelines.get(pair)
                if timeline and timeline[-1]["id"] == event["id"] and "delta" in timeline[-1]:
                    changes.append(dict(timeline[-1], pair=pair))
        model = getattr(self.world, "model", None)
        metrics = dict(stamp, encounters=len(tick["encounters"]), distinct_pairs=len(self.met),
                       chance_encounters=len(tick["encounters"]) - planned, scheduled_encounters=planned,
                       new_eligible_chance_meetings=discoveries, eligible_pairs=len(self.eligible),
                       eligible_pairs_met=len(self.met & self.eligible), bookings=len(tick.get("calendar_updates", [])),
                       score_changes=changes, llm_calls=self.world.budget.calls,
                       elapsed_seconds=round(monotonic() - self.started, 3))
        if model:
            metrics["tokens"] = model.tokens
        append_line(self.metrics, metrics)
        self.manifest["completed_ticks"] = tick["tick"]
        self.save_manifest()


@contextmanager
def run_log(directory, world, run_type, engine, requested_ticks):
    if run_type not in RUN_TYPES:
        raise ValueError("run_type must be test or actual")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    with ExitStack() as files:
        log = RunLog(directory, world, run_type, engine, requested_ticks, files)
        try:
            yield log
            write_json(directory / "graph.json", world.graph.snapshot())
            write_json(directory / "relationships.json", [
                dict(pair=pair, events=events) for pair, events in world.graph.timelines.items()])
            write_json(directory / "matches.json", world.graph.shortlist(world.people))
            log.manifest["status"] = "completed"
        except BaseException as exc:
            log.manifest.update(status="failed", error_type=type(exc).__name__)
            raise
        finally:
            budget = world.budget
            log.manifest.update(runtime_seconds=round(monotonic() - budget.started, 3), target_seconds=180,
                                budget_usd=budget.usd_limit, known_cost_usd=round(budget.known_usd, 6),
                                reserved_or_used_usd=round(budget.committed_usd, 6))
            if hasattr(world, "hybrid_stats"):
                log.manifest.update(world.hybrid_stats)
            log.manifest.update(finished_at=datetime.now(timezone.utc).isoformat(), llm_calls=world.budget.calls)
            model = getattr(world, "model", None)
            if model:
                log.manifest.update(model=model.name, tokens=model.tokens)
            log.save_manifest()
