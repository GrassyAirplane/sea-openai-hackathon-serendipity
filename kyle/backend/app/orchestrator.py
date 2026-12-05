"""Run the clock, collect agent actions, and persist simulated evidence."""

import random
from copy import deepcopy
from dataclasses import asdict
from typing import Optional, Protocol, Sequence

from . import stub
from .llm import CallBudget
from .match import RelationshipGraph
from .run_logs import run_log
from .profiles import load_personas
from .schemas import Action, AgentState, Persona, Venue
from .worldbox import DATA, WorldBox

TIMES = ("09:00", "11:00", "13:00", "15:00", "18:00", "21:00")


class ChooseAction(Protocol):
    def __call__(self, *, persona: Persona, state: AgentState, time: str,
                 open_venues: Sequence[Venue]) -> Action: ...


class Orchestrator:
    def __init__(self, seed, choose_action: Optional[ChooseAction] = None,
                 personas_path=None, venues=None, people=None):
        self.choose_action = choose_action
        self.seed = seed
        self.rng = random.Random(seed)
        self.budget = CallBudget()
        self.people = people if people is not None else load_personas(personas_path or DATA / "fixtures/npcs.json")
        self.city = WorldBox(venues)
        self.states = {p.id: AgentState(p.id) for p in self.people}
        self.graph = RelationshipGraph()
        self.tick = 0
        self.bookings = {}
        self.daily_meetings = {p.id: 0 for p in self.people}

    converse = staticmethod(stub.converse)

    def run_tick(self, tick):
        if tick != self.tick + 1 or not 1 <= tick <= len(TIMES):
            raise ValueError("Ticks must run in sequence from 1 through 6")
        return self.advance(tick, TIMES[tick - 1])

    def advance(self, tick, hour, compact=False, day=1):
        if tick != self.tick + 1:
            raise ValueError("Expected the next simulation tick")
        venues = self.city.open_venues(hour)
        residents = list(self.people)
        self.rng.shuffle(residents)
        actions = {}
        for person in residents:
            if self.choose_action is None:
                action = stub.decide(person, venues, self.rng)
            else:
                action = self.choose_action(
                    persona=deepcopy(person), state=deepcopy(self.states[person.id]),
                    time=hour, open_venues=deepcopy(venues),
                )
            if not isinstance(action, Action) or not all(
                isinstance(v, str) for v in (action.go_to, action.second_choice)
            ):
                raise ValueError(f"Invalid action for {person.id}")
            actions[person.id] = action

        bookings = self.bookings.pop(tick, [])
        booked = {pid: plan for plan in bookings for pid in plan["participants"]}
        planned_actions = dict(actions)
        if booked:
            # Seat reserved parties before walk-ins and keep each party together.
            residents.sort(key=lambda person: person.id not in booked)
            for pid, plan in booked.items():
                actions[pid] = Action(plan["venue"], "home")
        occupied = self.city.move(residents, actions, venues, self.states)
        memory_lengths = {pid: len(state.memory) for pid, state in self.states.items()}
        encounters = []
        for venue in venues:
            occupants = {p.id: p for p in occupied[venue.id]}
            groups = [[occupants[pid] for pid in plan["participants"]]
                      for plan in bookings if plan["venue"] == venue.id]
            groups.extend(self.city.groups([p for p in occupants.values() if p.id not in booked], actions))
            for index, group in enumerate(groups, 1):
                event = self.converse(group, venue.id, tick, index)
                encounters.append(asdict(event))
                self.graph.record(event, day, hour)
                for person in group:
                    self.states[person.id].memory.append(event.id)
                    self.daily_meetings[person.id] += 1

        if tick % 2 == 0:
            for state in self.states.values():
                meetings = self.daily_meetings[state.persona_id]
                state.memory.append(f"Reflection: I have joined {meetings} conversations today.")

        self.tick = tick
        return dict(tick=tick, time=hour, seed=self.seed,
                    agent_mode="stub" if self.choose_action is None else "custom_decisions_stub_social",
                    actions={pid: asdict(action) for pid, action in actions.items()},
                    agents=[dict(dict(persona_id=s.persona_id, location=s.location) if compact else asdict(s),
                                 planned_location=planned_actions[s.persona_id].go_to,
                                 **({"booking": booked[s.persona_id]} if s.persona_id in booked else {}))
                            for s in self.states.values()],
                    memory_updates={pid: state.memory[memory_lengths[pid]:] for pid, state in self.states.items()
                                    if len(state.memory) > memory_lengths[pid]},
                    encounters=encounters, llm_calls=self.budget.calls,
                    **({} if compact else {"graph": self.graph.snapshot()}))

    def run_day(self, directory, ticks=len(TIMES), *, run_type="test"):
        if self.tick or not 1 <= ticks <= len(TIMES):
            raise ValueError("Start a new run with 1 to 6 ticks")
        with run_log(directory, self, run_type, "offline", ticks) as log:
            for tick in range(1, ticks + 1):
                snapshot = self.run_tick(tick)
                log.tick(snapshot)
                if tick < ticks:
                    yield snapshot
        yield snapshot
