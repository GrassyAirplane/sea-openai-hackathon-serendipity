"""Build the KL city replay with the ten synthetic residents and five daily ticks."""

import argparse
import json
import random

from . import city_life
from dataclasses import asdict
from pathlib import Path

from .orchestrator import Orchestrator
from .run_logs import RUN_TYPES, run_path, write_json
from .schemas import Action, Venue
from .social import SocialMemory
from .season import simulate, SCHEDULE
from .worldbox import DATA, compatible

# A schematic, west-to-east view. Buildings inside these districts represent simulated venues.
DISTRICTS = ["Bangsar", "Brickfields", "Pasar Seni", "Bukit Bintang", "KLCC"]
STATIONS = ["Bangsar", "KL Sentral", "Pasar Seni", None, "KLCC"]
# Each column is one neighbourhood. Each row has a distinct urban function.
BLOCKS = [
    ("terraces", "Telawi terraces", "Terrace homes", "housing", 0,0),
    ("flats", "Brickfields flats", "Apartments", "flats", 1,0),
    ("market", "Central Market print studio", "Arts & crafts", "market", 2,0),
    ("pavilion", "Pavilion food court", "Lunch counter", "mall", 3,0),
    ("suria", "Suria food hall", "Food hall", "towers", 4,0),
    ("grocer", "Village grocery aisle", "Grocer", "grocer", 0,1),
    ("office", "Sentral design office", "Workplace", "office", 1,1),
    ("kopi", "Chinatown kopitiam", "Coffee shop", "cafe", 2,1),
    ("alor", "Alor grill stall", "Hawker street", "hawker", 3,1),
    ("park", "KLCC Park", "Park & run club", "park", 4,1),
    ("clinic", "Telawi clinic", "Community clinic", "clinic", 0,2),
    ("mamak", "Banana-leaf canteen", "Banana-leaf lunch", "restaurant", 1,2),
    ("books", "Petaling book exchange", "Bookshop", "books", 2,2),
    ("music", "Changkat jazz room", "Live music", "music", 3,2),
    ("pool", "KLCC residences", "Condominiums", "condo", 4,2),
    ("court", "Bangsar badminton hall", "Doubles court", "court", 0,3),
    ("gym", "Neighbourhood gym", "Weights room", "gym", 1,3),
    ("trail", "Forest loop trail", "Hiking trail", "trail", 2,3),
    ("noodles", "Wok & Broth", "Noodle restaurant", "noodles", 3,3),
    ("studio", "Community arts studio", "Rehearsal & photo rooms", "studio", 4,3),
]
HOMES = ["terraces", "flats", "pool"]
ACTIVITIES = {
    "09:00": ["home", "kopi", "mamak", "park", "office"],
    "11:00": ["office", "office", "grocer", "clinic", "market", "pavilion", "suria", "books"],
    "13:00": ["mamak", "kopi", "suria", "pavilion"],
    "18:00": ["park", "alor", "music", "grocer", "market", "books", "home"],
    "21:00": ["home", "home", "home", "music", "alor", "home"],
}
INTERESTS = {"park": ["running","birds"], "books":["books","poetry"], "music":["jazz","music"],
             "kopi":["coffee"], "market":["sketching","photography"], "alor":["food"]}


class KLCity(Orchestrator):
    def __init__(self, seed, personas_path=None, *, people=None):
        self.blocks = {id_: dict(id=id_, label=label, category=category, kind=kind,
                                 district=DISTRICTS[col], col=col, row=row)
                       for id_, label, category, kind, col, row in BLOCKS}
        self.lives = (json.loads((DATA / "fixtures/resident_lives.json").read_text())
                      if personas_path is None and not any(p.is_real_user for p in people or []) else {})
        self.previous_meetings = {}
        self.day = 1
        venues = []
        for id_, block in self.blocks.items():
            hours = [hour for hour in SCHEDULE if id_ in ACTIVITIES[hour]]
            if self.lives or people is not None:
                hours = list(SCHEDULE)
                if id_ in {"office","clinic","market","trail","books"}:
                    hours.remove("21:00")
            venues.append(Venue(id_, block["label"], 6, list(SCHEDULE) if id_ in HOMES else hours,
                                INTERESTS.get(id_, [])))
        super().__init__(seed, choose_action=self.choose_destination, venues=venues,
                         personas_path=personas_path, people=people)
        self.homes = {p.id: HOMES[i % len(HOMES)] for i, p in enumerate(self.people)}

        self.social = SocialMemory(self.people) if self.lives else None

    def routine(self, person, hour):
        life = self.lives[person.id]
        weekday = city_life.calendar_day(self.day).weekday()
        for entry in life["commitments"]:
            if (weekday,hour)==(entry["day"],entry["time"]):
                return [entry["venue"]]
        working = weekday in life["workdays"]
        if not working and hour == "11:00":
            # Two pre-booked daytime check-ups per resident in the synthetic year.
            week = (self.day - 1) // 7
            off_day = next(i for i in range(7) if i not in life["workdays"])
            appointment_week = sum(map(ord, person.id)) % 26
            if weekday == off_day and week % 26 == appointment_week:
                return ["clinic"]
        if hour == "11:00" and working:
            return [life["workplace"]]
        if hour == "09:00":
            if working:
                return [life["workplace"],life["breakfast"],life["breakfast"]]
            return [*life["days_off"],life["breakfast"],"home"]
        if hour == "13:00":
            return [life["lunch"],life["lunch"],"mamak","noodles","pavilion","suria"]
        if hour == "21:00":
            return ["home","home","home",life["evenings"][0],"alor"]
        if working:
            return life["evenings"] + ["home","grocer"]
        return life["days_off"] + life["evenings"]

    def converse(self, group, venue, tick, index):
        if self.lives:
            event = city_life.conversation(group, venue, tick, index, self.lives, self.previous_meetings,
                                           self.rng, self.blocks, self)
        else:
            event = super().converse(group, venue, tick, index)
        cue = self.social.prepare(event) if self.social else None
        if cue:
            self.social.add_dialogue(event, cue)
        self.apply_generated_dialogue(event, cue)
        if self.social:
            self.social.remember(event, cue)
        if cue:
            self.social_events[event.id] = cue
        return event

    def apply_generated_dialogue(self, event, cue):
        """Hybrid simulations can supply the final spoken lines before residents remember them."""


    def available_outing(self, a, b, venue, tick):
        """Find an open shared evening without displacing a standing commitment."""
        pair = [a.id, b.id]
        if any(set(plan["participants"]) == set(pair) for plans in self.bookings.values() for plan in plans):
            return None
        hour = "18:00"
        place = next((v for v in self.city.open_venues(hour) if v.id == venue), None)
        if place is None:
            return None
        for day in range(self.day + 1, self.day + 8):
            target = (day - 1) * len(SCHEDULE) + SCHEDULE.index(hour) + 1
            if target > getattr(self, "end_tick", float("inf")):
                break
            weekday = city_life.calendar_day(day).weekday()
            if any(c["day"] == weekday and c["time"] == hour for pid in pair
                   for c in self.lives.get(pid, {}).get("commitments", [])):
                continue
            existing = self.bookings.get(target, [])
            if any(set(pair).intersection(p["participants"]) for p in existing):
                continue
            if 2 + sum(len(p["participants"]) for p in existing if p["venue"] == venue) > place.capacity:
                continue
            date = compatible(a, b) and not (a.deal_breakers or b.deal_breakers)
            return dict(day=day, time=hour, tick=target, venue=venue, participants=pair,
                        kind="Date" if date else "Shared outing", source_tick=tick, source_day=self.day)
        return None

    def book_outing(self, plan, scene, lines):
        plan.update(source_id=scene, quotes=[asdict(turn) for turn in lines])
        self.bookings.setdefault(plan["tick"], []).append(plan)
        self.new_bookings.append(plan)

    def choose_destination(self, *, persona, state, time, open_venues):
        if self.lives:
            available = {v.id for v in open_venues} | {"home"}
            choices = [v for v in self.routine(persona,time) if v in available]
            weekday = city_life.calendar_day(self.day).weekday()
            weekly = random.Random(f"{self.seed}/{persona.id}/{weekday}/{time}")
            primary = weekly.choice(choices or ["home"])
            fallback = weekly.choice([v for v in choices if v != primary] or ["home"])
            return Action(primary, fallback)
        choices = ACTIVITIES[time]
        weights = [1 + len(set(persona.interests).intersection(INTERESTS.get(v, []))) for v in choices]
        primary = self.rng.choices(choices, weights=weights)[0]
        fallback = self.rng.choice([v for v in choices if v != primary])
        return Action(primary, fallback)

    def journey(self, origin, destination):
        a, b = self.blocks[origin]["col"], self.blocks[destination]["col"]
        legs = []
        if a != b:
            if a == 3:
                legs.append(["Bus", "Bukit Bintang", "Pasar Seni"])
                a = 2
            arrival = 2 if b == 3 else b
            if a != arrival:
                legs.append(["LRT", STATIONS[a], STATIONS[arrival]])
            if b == 3:
                legs.append(["Bus", "Pasar Seni", "Bukit Bintang"])
        elif origin != destination:
            legs.append(["Walk", self.blocks[origin]["label"], self.blocks[destination]["label"]])
        return dict(origin=origin, destination=destination, legs=legs)

    def activity_at(self, id_, destination, day, hour):
        if not self.lives:
            return "Time at home" if destination in HOMES else self.blocks[destination]["category"]
        life = self.lives[id_]
        working = city_life.calendar_day(day).weekday() in life["workdays"]
        if destination == "clinic":
            activity = "Scheduled check-up"
        elif destination in HOMES:
            activity = "Breakfast at home" if hour=="09:00" else "Time at home"
        elif working and destination==life["workplace"] and hour in ("09:00","11:00"):
            activity = "Work shift · " + life["occupation"]
        else:
            activity = {"09:00":"Morning visit","11:00":"Day off","13:00":"Lunch",
                        "18:00":"Evening activity","21:00":"Night out"}[hour] + " · " + self.blocks[destination]["category"]
        for entry in life["commitments"]:
            if (city_life.calendar_day(day).weekday(),hour,destination)==(entry["day"],entry["time"],entry["venue"]):
                activity = entry["activity"]
        return activity

    def advance(self, tick, hour, compact=False, day=1):
        self.day = day
        self.new_bookings = []
        self.social_events = {}
        self.current_bookings = self.bookings.get(tick, [])
        previous = {id_: state.location for id_, state in self.states.items()}
        record = super().advance(tick, hour, compact, day)
        record["agent_mode"] = "kl_routine_stub_social"
        record["calendar_updates"] = self.new_bookings
        for event in record["encounters"]:
            if event["id"] in self.social_events:
                event["social_context"] = self.social_events[event["id"]]
        for agent in record["agents"]:
            id_ = agent["persona_id"]
            origin, destination = previous[id_], agent["location"]
            if origin == "home":
                origin = self.homes[id_]
            if destination == "home":
                destination = self.homes[id_]
            if agent["planned_location"] == "home":
                agent["planned_location"] = self.homes[id_]
            agent["planned_activity"] = self.activity_at(id_, agent["planned_location"], day, hour)
            agent["activity"] = self.activity_at(id_, destination, day, hour)
            if "booking" in agent:
                agent["activity"] = agent["booking"]["kind"]
            agent.update(location=destination, journey=self.journey(origin, destination))
        return record


    def save_layout(self, folder):
        write_json(folder / "city-layout.json", dict(blocks=self.blocks, districts=DISTRICTS,
                   stations=STATIONS, start_date=city_life.START.isoformat(),
                   residents={p.id: dict(self.lives[p.id], bio=p.bio, age=p.age, interests=p.interests,
                                         temperament=p.conversation_style, values=p.values) for p in self.people if p.id in self.lives},
                   venues=[asdict(v) for v in self.city.venues]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--run-id", default="kl_timetable")
    parser.add_argument("--run-type", choices=RUN_TYPES, default="test")
    args = parser.parse_args()
    if not args.run_id or Path(args.run_id).name != args.run_id or args.run_id in {".", ".."}:
        parser.error("Choose a run directory name")
    world = KLCity(args.seed)
    folder = run_path(args.run_type, args.run_id)
    if folder.exists():
        parser.error("Run already exists. Use --run-id to save a new one.")
    result = simulate(world, folder, args.days, run_type=args.run_type)
    print(f"{len(world.people)} residents · {result['ticks']} ticks · {folder.name}")


if __name__ == "__main__":
    main()
