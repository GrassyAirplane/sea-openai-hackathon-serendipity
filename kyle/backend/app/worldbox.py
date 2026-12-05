"""Shared city rules for movement and encounters."""

import json
from collections import defaultdict
from pathlib import Path

from .schemas import Venue

DATA = Path(__file__).resolve().parents[1] / "data"


def compatible(a, b):
    return (a.id != b.id and a.age >= 18 and b.age >= 18
            and a.matching_opt_in and b.matching_opt_in
            and a.relationship_goal == b.relationship_goal == "life_partner"
            and {a.gender, b.gender} == {"man", "woman"}
            and a.gender in b.seeking and b.gender in a.seeking)


class WorldBox:
    def __init__(self, venues=None):
        if venues is None:
            venues = [Venue(**row) for row in json.loads((DATA / "city.json").read_text())]
        self.venues = venues

    def open_venues(self, hour):
        return [venue for venue in self.venues if hour in venue.hours]

    def move(self, residents, actions, venues, states):
        capacities = {venue.id: venue.capacity for venue in venues}
        occupied = defaultdict(list)
        for person in residents:
            action = actions[person.id]
            destination = "home"
            for choice in (action.go_to, action.second_choice):
                if choice == "home":
                    break
                if choice in capacities and len(occupied[choice]) < capacities[choice]:
                    destination = choice
                    break
            states[person.id].location = destination
            occupied[destination].append(person)
        return occupied

    def groups(self, residents, actions):
        waiting = list(residents)
        while len(waiting) >= 2:
            first = waiting.pop()
            partner = next((p for p in waiting if p.id == actions[first.id].approach), None)
            if partner is None:
                partner = next((p for p in waiting if compatible(first, p)), waiting[0])
            waiting.remove(partner)
            group = [first, partner]
            if len(waiting) == 1:
                group.append(waiting.pop())
            yield group
