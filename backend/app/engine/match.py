"""Directional evidence and the end-of-run matchmaker."""

from dataclasses import asdict
from itertools import combinations

from .schemas import Edge
from .worldbox import compatible


POLICY = "life_partner_my_v1"


def mutual_score(forward, reverse):
    return min(forward.mean_affinity, reverse.mean_affinity) * (1 - 0.5 ** forward.encounters)


class RelationshipGraph:
    def __init__(self):
        self.edges = {}

        self.scenes = {}
        self.timelines = {}

    def record(self, event, day=1, hour=""):
        before = {}
        reasons = {}
        signals = {}
        for affinity in event.affinity:
            key = (affinity.source, affinity.target)
            if key not in self.edges:
                self.edges[key] = Edge(*key)
            pair = tuple(sorted(key))
            edge = self.edges[key]
            if event.id in edge.encounter_ids:
                continue
            if pair not in before:
                reverse = self.edges.get(key[::-1])
                before[pair] = mutual_score(edge, reverse) if reverse else 0.0
                reasons[pair] = affinity.reason
                signals[pair] = affinity
            self.edges[key].observe(affinity.score, event.id)

        for pair in combinations(sorted(event.participants), 2):
            timeline = self.timelines.setdefault(pair, [])
            base = dict(id=event.id, day=day, tick=event.tick, time=hour, venue=event.venue_id)
            if pair not in before:
                if not any((a.source,a.target) in (pair,pair[::-1]) for a in event.affinity):
                    if not timeline or timeline[-1]["id"] != event.id:
                        timeline.append(base)
                continue
            previous = before[pair]
            if pair not in self.edges or pair[::-1] not in self.edges:
                continue
            score = mutual_score(self.edges[pair], self.edges[pair[::-1]])
            signal = signals[pair]
            quotes = [asdict(event.turns[i]) for i in signal.evidence_turns]
            sample = min(a.score for a in event.affinity if (a.source,a.target) in (pair,pair[::-1]))
            if not quotes:
                for speaker in pair:
                    turn = next((t for t in event.turns if t.speaker == speaker), None)
                    if turn:
                        quotes.append(asdict(turn))
            scene = dict(base, quotes=quotes, sample=sample,
                         directional_means=[self.edges[key].mean_affinity for key in (pair, pair[::-1])],
                         encounter_count=self.edges[pair].encounters,
                         before=previous, after=score, delta=score-previous, reason=reasons[pair])
            timeline.append(scene)
            if score <= previous or len(quotes) != 2:
                continue
            scenes = self.scenes.setdefault(pair, [])
            scenes.append(scene)
            scenes.sort(key=lambda s: -s["delta"])
            del scenes[3:]

    def snapshot(self):
        return [asdict(edge) for edge in self.edges.values()]

    def shortlist(self, people):
        profiles = {p.id: p for p in people}
        candidates, review = [], []
        for (a, b), forward in self.edges.items():
            if a >= b or (b, a) not in self.edges:
                continue
            if not compatible(profiles[a], profiles[b]):
                continue
            if profiles[a].deal_breakers or profiles[b].deal_breakers:
                review.append({"participants": [a, b], "reason": "Unresolved deal-breakers"})
                continue
            reverse = self.edges[b, a]
            scenes = list(self.scenes.get((a, b), []))
            overlap = sorted(set(profiles[a].interests) & set(profiles[b].interests)) if all(
                "interests" in p.consent_share for p in (profiles[a], profiles[b])) else []
            reason = ("Shared interests: " + ", ".join(overlap) + ". ") if overlap else ""
            summary = (f"Both profiles opted into life-partner introductions and meet each other's "
                       f"stated preferences. {reason}The agents exchanged dialogue in "
                       f"{forward.encounters} simulated encounter(s). The score combines the weaker "
                       "directional average with the number of scored encounters.")
            candidates.append({
                "participants": [a, b],
                "mutual": mutual_score(forward, reverse), "summary": summary, "scenes": scenes,
                "encounters": forward.encounters,
                "encounter_ids": list(forward.encounter_ids),
            })

        selected, taken = [], set()
        for pair in sorted(candidates, key=lambda p: (-p["mutual"], p["participants"])):
            if taken.isdisjoint(pair["participants"]):
                selected.append(pair)
                taken.update(pair["participants"])
                if len(selected) == 3:
                    break
        return {"policy": POLICY, "matches": selected, "needs_review": sorted(review, key=lambda p: p["participants"])}
