"""Offline resident decisions and synthetic dialogue for integration runs."""

from itertools import permutations

from .worldbox import compatible
from .schemas import Action, Affinity, Encounter, Turn


def shared_interests(person):
    return person.interests if "interests" in person.consent_share else []


def decide(person, venues, rng):
    options = list(venues)
    rng.shuffle(options)
    options.sort(key=lambda v: len(set(v.interests) & set(person.interests)), reverse=True)
    destinations = [v.id for v in options] + ["home", "home"]
    return Action(*destinations[:2])


def converse(group, venue, tick, index):
    first = group[0]
    topics = shared_interests(first)
    opening = f"I like {topics[0]}. What brings you here?" if topics else "What brings you here?"
    turns = [Turn(first.id, opening)]
    for other in group[1:]:
        interests = shared_interests(other)
        common = [topic for topic in topics[:1] if topic in interests]
        if common:
            reply = f"I like {common[0]} too. How did you get into it?"
        elif interests:
            reply = f"I'm usually here for a break. I like {interests[0]}."
        else:
            reply = "Just taking a break. Mind if I join you?"
        turns.append(Turn(other.id, reply))
    turns.append(Turn(first.id, "Glad we got to talk."))
    scores = []
    for a, b in permutations(group, 2):
        # Only the opener and each respondent exchange turns in this scripted chat.
        if not compatible(a, b) or first.id not in (a.id, b.id):
            continue
        interests = shared_interests(a)
        overlap = set(interests) & set(shared_interests(b))
        score = 0.4 + 0.6 * len(overlap) / max(1, len(interests))
        scores.append(Affinity(a.id, b.id, round(score, 3), "Shared interests: " + ", ".join(sorted(overlap)) if overlap else "No shared interests declared"))
    return Encounter(f"t{tick}-{venue}-{index}", tick, venue, [p.id for p in group], turns, scores)
