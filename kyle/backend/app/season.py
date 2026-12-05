"""Run a continuous offline relationship graph over multiple simulated days."""

import argparse
from collections import defaultdict
from itertools import combinations
import json
import os
from uuid import uuid4

from .orchestrator import Orchestrator
from .run_logs import RUN_TYPES, run_log, run_path, write_json
from .worldbox import DATA, compatible

SCHEDULE = ("09:00", "11:00", "13:00", "18:00", "21:00")
CHECKPOINTS = {1, 3, 7, 14, 30, 90, 365}


def simulate(world, directory, days, *, run_type="test", tick_limit=None, on_tick=None, engine="offline"):
    if world.tick or days < 1:
        raise ValueError("Start with a fresh world and at least one day")
    limit = days * len(SCHEDULE) if tick_limit is None else tick_limit
    if not (days - 1) * len(SCHEDULE) < limit <= days * len(SCHEDULE):
        raise ValueError("Tick limit must fall in the final day")
    if engine == "offline":
        world.end_tick = limit
    with run_log(directory, world, run_type, engine, limit) as log:
        if hasattr(world, "save_layout"):
            world.save_layout(directory)
        return _record_season(world, directory, days, limit, on_tick, log)


def _record_season(world, directory, days, limit, on_tick, log):
    eligible = {tuple(sorted((a.id, b.id))) for a, b in combinations(world.people, 2)
                if compatible(a, b) and not (a.deal_breakers or b.deal_breakers)}
    observed_days = defaultdict(set)
    observed_venues = defaultdict(set)
    checkpoints = []
    encounters = 0
    with (directory / "days.jsonl").open("x", encoding="utf-8") as daily:
        for day in range(1, days + 1):
            offset = log.events.tell()
            day_evidence = set()
            for person in world.people:
                world.daily_meetings[person.id] = 0
            for within_day, hour in enumerate(SCHEDULE[:limit - world.tick], 1):
                tick = world.advance(world.tick + 1, hour, compact=True, day=day)
                tick.update(day=day, day_tick=within_day)
                for event in tick["encounters"]:
                    encounters += 1
                    day_evidence.add(event["id"])
                    for a, b in combinations(event["participants"], 2):
                        pair = tuple(sorted((a, b)))
                        observed_days[pair].add(day)
                        observed_venues[pair].add(event["venue_id"])
                log.tick(tick)
                if on_tick is not None:
                    on_tick(tick)
            seen = eligible.intersection(observed_days)
            repeated = sum(len(observed_days[p]) >= 3 for p in seen)
            shortlist = world.graph.shortlist(world.people)["matches"]
            for match in shortlist:
                match["encounter_ids"] = [eid for eid in match["encounter_ids"] if eid in day_evidence]
            edges = [dict(source=e.source, target=e.target, mean_affinity=e.mean_affinity,
                          encounters=e.encounters) for e in world.graph.edges.values()]
            daily.write(json.dumps(dict(day=day, offset=offset, graph=edges, matches=shortlist,
                                        eligible=len(eligible), met=len(seen), repeated=repeated)) + "\n")
            if day in CHECKPOINTS or day == days:
                checkpoints.append({
                    "day": day, "encounters": encounters, "unique_pairs": len(observed_days),
                    "eligible_seen": len(seen), "eligible_total": len(eligible),
                    "eligible_met_on_3_days": repeated,
                    "eligible_met_at_2_venues": sum(len(observed_venues[p]) >= 2 for p in seen),
                    "top_pairs": [m["participants"] for m in shortlist],
                })
    result = {"days": days, "schedule": SCHEDULE, "seed": world.seed, "ticks": world.tick,
              "llm_calls": world.budget.calls, "checkpoints": checkpoints}
    write_json(directory / "season.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--run-type", choices=RUN_TYPES, default="test")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")
    world = Orchestrator(int(os.getenv("SEED", "42")))
    path = run_path(args.run_type, "season-" + uuid4().hex[:12])
    result = simulate(world, path, args.days, run_type=args.run_type)
    for c in result["checkpoints"]:
        print(f"Day {c['day']:3d} | {c['encounters']:5d} encounters | "
              f"{c['eligible_seen']}/{c['eligible_total']} eligible pairs met | "
              f"{c['eligible_met_on_3_days']} met on 3+ days | {c['top_pairs']}")
    print(path)


if __name__ == "__main__":
    main()
