"""Resident-scoped replay of graph changes at a particular simulation tick."""

import json
from functools import lru_cache


@lru_cache(maxsize=4)
def read_timelines(path, modified):
    return json.loads(path.read_text(encoding="utf-8"))


def resident_metrics(timelines, resident, tick, peer=None, direction="all", offset=0):
    if tick < 1 or offset < 0 or direction not in {"all", "gains", "drops", "shared"}:
        raise ValueError("Invalid relationship history selection")
    peers, selected = [], []
    for entry in timelines:
        a, b = entry["pair"]
        if resident not in (a, b):
            continue
        other = b if resident == a else a
        past = [e for e in entry["events"] if e["tick"] <= tick]
        if not past:
            continue
        scored = [e for e in past if "after" in e]
        peers.append(dict(id=other, meetings=len(past), days=len({e["day"] for e in past}),
                          places=len({e["venue"] for e in past}), last_day=past[-1]["day"],
                          scored=len(scored), last_delta=scored[-1]["delta"] if scored else None, score=scored[-1]["after"] if scored else None))
        if peer == other:
            selected = past
    peers.sort(key=lambda p: (p["score"] is None, -(p["score"] or 0), -p["meetings"], p["id"]))
    if peer is None and peers:
        return resident_metrics(timelines, resident, tick, peers[0]["id"], direction, offset)
    points = {}
    for event in selected:
        if "after" in event:
            points[event["day"]] = event["after"]
    filtered = [event for event in reversed(selected) if direction == "all"
                or direction == "gains" and event.get("delta", 0) > 1e-9
                or direction == "drops" and event.get("delta", 0) < -1e-9
                or direction == "shared" and "after" not in event]
    return dict(resident=resident, through_tick=tick, peers=peers, peer=peer,
                daily_scores=list(points.items()), total=len(filtered),
                events=filtered[offset:offset+6])
