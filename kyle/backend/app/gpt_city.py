"""Profile-conditioned decisions, conversations and evidence in the KL simulation."""

from collections import defaultdict, deque
from itertools import combinations
from uuid import uuid4

from .city_life import calendar_day
from .kl_city import HOMES, KLCity
from .llm import ModelError, ResponsesModel
from .schemas import Action, Affinity, Encounter, Turn
from .run_logs import run_path
from .season import SCHEDULE, simulate as record_season
from .worldbox import compatible


def choice(options):
    return {"type": "string", "enum": list(options)}


def short_text(value, limit):
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ModelError("Model returned an invalid line of dialogue or explanation")
    return value.strip()


class GPTCity(KLCity):
    def __init__(self, people):
        super().__init__(42, people=people)
        self.labels = {p.id: f"R{i}" for i, p in enumerate(people, 1)}
        self.recent = defaultdict(lambda: deque(maxlen=2))
        self.last_exchange = {}
        self.weekly_actions = {}

    def profile_context(self, person):
        if person.is_real_user:
            return {k: getattr(person, k) for k in person.consent_share}
        life = self.lives[person.id]
        return dict(bio=person.bio, name=person.name, interests=person.interests, values=person.values,
                    style=person.conversation_style, humour=person.humour, rhythm=person.daily_rhythm,
                    **{k: life[k] for k in ("occupation", "project", "habits", "voice")})

    def choose_destination(self, *, persona, state, time, open_venues):
        places = {v.id: v.name for v in open_venues if v.id not in HOMES}
        places["home"] = "Your own home"
        context = dict(profile=self.profile_context(persona), current_location=state.location,
                       weekday=calendar_day(self.day).strftime("%A"), day=self.day, time=time,
                       venues=places, recent_encounters=list(self.recent[persona.id]))
        if self.lives:
            context["usual_destinations"] = self.routine(persona, time)
        slot = (persona.id, context["weekday"], time, tuple(context.get("usual_destinations", [])))
        if slot in self.weekly_actions:
            return self.weekly_actions[slot]
        allowed = choice(places)
        action = self.model.ask("destination", "Choose where you would realistically spend this time "
                                "in Kuala Lumpur, plus a fallback. Follow your everyday commitments.",
                                context, {"destination": allowed, "fallback": allowed})
        if any(v not in places for v in (action["destination"], action["fallback"])):
            raise ModelError("Model selected an unavailable venue")
        self.weekly_actions[slot] = Action(action["destination"], action["fallback"])
        return self.weekly_actions[slot]

    def exchange(self, a, b, venue, transcript, turns, scene):
        pair = tuple(sorted((a.id, b.id)))
        start = len(turns)
        plan = None
        if compatible(a, b) and not (a.deal_breakers or b.deal_breakers):
            plan = self.available_outing(a, b, "kopi", self.tick + 1)
        invitation = None
        for speaker, listener in ((a, b), (b, a), (a, b)):
            context = dict(speaker=self.labels[speaker.id], listener=self.labels[listener.id],
                           profile=self.profile_context(speaker), venue=self.blocks[venue]["label"],
                           day=self.day, time=self.hour, previous_exchange=self.last_exchange.get(pair, []),
                           scene_so_far=transcript)
            fields = {"line": {"type": "string"}}
            if plan:
                options = ["none"]
                if invitation and invitation.speaker != speaker.id:
                    options.append("accept")
                elif invitation is None and len(turns) - start < 2:
                    options.append("invite")
                fields["calendar_action"] = choice(options)
                context["available_date"] = dict(day=calendar_day(plan["day"]).isoformat(),
                                                 time=plan["time"], venue=self.blocks[plan["venue"]]["label"])
            if any(set(p["participants"]) == set(pair) for p in self.current_bookings):
                context["occasion"] = "Attending your previously agreed date together."
            answer = self.model.ask("speak", "Speak one short natural line as the speaker to the listener. "
                                    "Respond to the last relevant remark or start with what is happening here. "
                                    "Use only supplied personal facts. Allow awkwardness, ordinary small talk "
                                    "or genuine interest. Do not force romance or narrate anyone else's lines. "
                                    "Use calendar_action invite only if your line explicitly proposes the "
                                    "offered date, time and venue. Use accept only if your line agrees to that "
                                    "invitation. Otherwise use none. Keep the line under 240 characters.", context, fields)
            line = short_text(answer["line"], 240)
            turns.append(Turn(speaker.id, line))
            if plan:
                action = answer["calendar_action"]
                if action not in options:
                    raise ModelError("Invalid simulated calendar action")
                if action == "invite":
                    invitation = turns[-1]
                elif action == "accept":
                    self.book_outing(plan, scene, [invitation, turns[-1]])
                    plan = None
            transcript.append(dict(speaker=self.labels[speaker.id], to=self.labels[listener.id], line=line))
        excerpt = transcript[start:]
        self.last_exchange[pair] = excerpt
        for person in (a, b):
            self.recent[person.id].append(dict(day=self.day, venue=venue, exchange=excerpt))
        if not compatible(a, b):
            return []
        return self.score(a, b, venue, excerpt, start)

    def score(self, a, b, venue, exchange, start):
        number = {"type": "number"}
        answer = self.model.ask("affinity", "Judge only this simulated exchange. Set partner_evidence "
                                "to false for routine courtesy, simple friendship or insufficient evidence. "
                                "Set it to true for an observable opening toward a date, reciprocation, "
                                "or a declined romantic overture. Score each direction from 0 to 1. "
                                "Use low scores for disengagement. "
                                "Ground each brief reason in the lines. Pick A's more informative line.",
                                dict(A=self.labels[a.id], B=self.labels[b.id], venue=venue, exchange=exchange),
                                dict(partner_evidence={"type": "boolean"}, a_score=number, b_score=number, a_reason={"type": "string"},
                                     b_reason={"type": "string"}, a_line=choice(["first", "last"])))
        if type(answer["partner_evidence"]) is not bool:
            raise ModelError("Model returned an invalid evidence flag")
        if not answer["partner_evidence"]:
            return []
        if answer["a_line"] not in ("first", "last"):
            raise ModelError("Model cited an unknown line")
        cited = [start if answer["a_line"] == "first" else start + 2, start + 1]
        signals = []
        for source, target, key in ((a, b, "a"), (b, a, "b")):
            value = answer[key + "_score"]
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ModelError("Model returned an out-of-range affinity")
            signals.append(Affinity(source.id, target.id, value,
                                    short_text(answer[key + "_reason"], 500), cited))
        return signals

    def converse(self, group, venue, tick, index):
        transcript, turns, affinity = [], [], []
        scene = f"t{tick}-{venue}-{index}"
        for a, b in combinations(group, 2):
            affinity.extend(self.exchange(a, b, venue, transcript, turns, scene))
        return Encounter(scene, tick, venue, [p.id for p in group], turns, affinity)

    def advance(self, tick, hour, compact=False, day=1):
        self.hour = hour
        record = super().advance(tick, hour, compact, day)
        record["agent_mode"] = "gpt"
        return record

    def simulate(self, ticks, model_factory=ResponsesModel, *, directory=None, run_type="test"):
        # Each resident moves once. Each co-located pair uses three lines and at most one score.
        # Groups have two or three people; triples maximize pairs per resident.
        n = len(self.people)
        max_pairs = 3 * (n // 3) + int(n % 3 == 2)
        upper = ticks * (n + 4 * max_pairs)
        if upper > self.budget.limit:
            raise ValueError(f"This run could use {upper} calls; server limit is {self.budget.limit}. Select fewer ticks or residents.")
        self.model = model_factory(self.budget)
        events = []
        try:
            if directory is None:
                directory = run_path(run_type, uuid4().hex)
            days = (ticks + len(SCHEDULE) - 1) // len(SCHEDULE)
            record_season(self, directory, days, run_type=run_type, tick_limit=ticks,
                          engine="gpt", on_tick=events.append)
            return dict(self.graph.shortlist(self.people), engine="gpt", dialogue="simulated",
                        model=self.model.name, ticks=ticks, events=events, graph=self.graph.snapshot(),
                        relationships=[dict(pair=pair, events=values) for pair, values in self.graph.timelines.items()],
                        llm_calls=self.budget.calls, tokens=self.model.tokens)
        finally:
            self.model.close()
