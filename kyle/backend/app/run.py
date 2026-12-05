"""Run or replay an offline city day from the backend directory."""

import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

from .match import POLICY
from .orchestrator import Orchestrator, TIMES
from .run_logs import RUN_TYPES, run_path


def show_tick(snapshot):
    print(f"Tick {snapshot['tick']} at {snapshot['time']} | "
          f"{len(snapshot['encounters'])} encounters | {snapshot['llm_calls']} LLM calls")


def show_evidence(snapshot, pair):
    meetings = 0
    for event in snapshot["encounters"]:
        if not pair.issubset(event["participants"]):
            continue
        meetings += 1
        print(f"{snapshot['time']} | {event['venue_id']} | {event['id']}")
        for turn in event["turns"]:
            print(f"  {turn['speaker']}: {turn['text']}")
        for score in event["affinity"]:
            if {score["source"], score["target"]} == pair:
                print(f"  {score['source']} -> {score['target']}: {score['score']:.3f}")
    return meetings


def show_matches(directory):
    path = directory / "matches.json"
    if not path.exists():
        print("No saved shortlist for this run.")
        return
    result = json.loads(path.read_text())
    if result.get("policy") != POLICY:
        print("Archived run predates the life-partner eligibility policy.")
        return
    print(f"Shortlist: {len(result['matches'])} pairs | needs review: {len(result['needs_review'])}")
    for pair in result["matches"]:
        a, b = pair["participants"]
        print(f"  {a} + {b} | {pair['encounters']} meetings | mutual {pair['mutual']:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["live", "replay"], default="live")
    parser.add_argument("--ticks", type=int, choices=range(1, len(TIMES) + 1))
    parser.add_argument("--personas", type=Path, help="JSON array of confirmed Persona records")
    parser.add_argument("--run-id", help="Saved run directory name to replay")
    parser.add_argument("--pair", nargs=2, metavar=("A", "B"),
                        help="Show saved transcripts and directional scores for two resident IDs")
    parser.add_argument("--run-type", choices=RUN_TYPES, default="test")
    args = parser.parse_args()
    try:
        if args.mode == "replay":
            if not args.run_id or Path(args.run_id).name != args.run_id or args.run_id == "..":
                parser.error("Replay requires --run-id with a single directory name")
            if args.ticks is not None or args.personas:
                parser.error("--ticks and --personas apply to live runs")
            directory = run_path(args.run_type, args.run_id, replay=True)
            pair = set(args.pair or [])
            if args.pair and len(pair) != 2:
                parser.error("--pair requires two different resident IDs")
            print(f"Replay | {args.run_id}")
            meetings = 0
            with (directory / "events.jsonl").open(encoding="utf-8") as events:
                for line in events:
                    snapshot = json.loads(line)
                    if pair:
                        meetings += show_evidence(snapshot, pair)
                    else:
                        show_tick(snapshot)
            if pair:
                print(f"Recorded meetings: {meetings}")
        else:
            if args.run_id or args.pair:
                parser.error("--run-id and --pair apply to replay")
            world = Orchestrator(seed=int(os.getenv("SEED", "42")), personas_path=args.personas)
            if any(p.is_real_user for p in world.people):
                parser.error("For real participants, submit confirmed profiles via POST /v1/runs")
            directory = run_path(args.run_type, uuid4().hex)
            print(f"Offline stub agents | seed {world.seed} | {len(world.people)} residents")
            for snapshot in world.run_day(directory, args.ticks or len(TIMES), run_type=args.run_type):
                show_tick(snapshot)
        show_matches(directory)
        print(directory / "events.jsonl")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Run failed: {exc}\n")


if __name__ == "__main__":
    main()
