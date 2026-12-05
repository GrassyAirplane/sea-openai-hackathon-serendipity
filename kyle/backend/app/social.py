"""Firsthand meetings and advice carried between synthetic city encounters."""

from .schemas import Turn
from .worldbox import compatible


# Residents can mention a shared public activity, without repeating a private conversation.
PUBLIC_ACTIVITIES = {
    "books": "browsing books", "park": "walking in the park", "court": "playing badminton",
    "music": "listening to music", "kopi": "getting coffee", "trail": "hiking",
    "noodles": "getting noodles", "alor": "getting dinner", "mamak": "having lunch",
    "pavilion": "having lunch", "suria": "getting food", "gym": "working out",
}


# Each fallback perspective has a corresponding question the seeker can try in person.
PERSPECTIVES = (
    ("I'd ask what they'd actually like to do. Makes it easier for them to suggest something else.",
     "If we did something together, what would you pick?"),
    ("You don't have to figure it all out now. Tell them you enjoyed the chat and see how they respond.",
     "I enjoyed talking last time. How's your week been since then?"),
    ("Maybe they're busy. Give them a choice between making a plan and just catching up here.",
     "Would you like to plan something, or keep catching up when we bump into each other?"),
)


def visible_context(cue, resident):
    if not cue or (cue["kind"] == "recall" and cue["owner"] != resident):
        return None
    # A participant can hear the conversation, without access to the other meetings' journals.
    return {k: cue[k] for k in ("kind", "owner", "advisor", "subject", "quote", "source_scene")}


class SocialMemory:
    def __init__(self, people):
        self.people = {p.id: p for p in people}
        self.met = {p.id: {} for p in people}
        self.advice = {}
        self.last_chat = {}

    def prepare(self, event):
        if len(event.participants) != 2:
            return None
        a, b = (self.people[pid] for pid in event.participants)
        if compatible(a, b):
            for owner, subject in ((a, b), (b, a)):
                note = self.advice.pop((owner.id, subject.id), None)
                if note:
                    return dict(kind="recall", **note)
            return None
        # Leave room for ordinary conversation. Give a new topic time to emerge.
        friends = tuple(sorted(event.participants))
        if event.tick - self.last_chat.get(friends, -100) < 15:
            return None
        for subject_id, meeting in reversed(self.met[a.id].items()):
            subject = self.people[subject_id]
            if (subject_id == b.id or not compatible(a, subject) or a.deal_breakers or subject.deal_breakers
                    or (a.id, subject_id) in self.advice or event.tick - meeting["tick"] > 35):
                continue
            self.last_chat[friends] = event.tick
            mutual = self.met[b.id].get(subject_id)
            return dict(kind="advice", owner=a.id, advisor=b.id, subject=subject_id,
                        subject_name=subject.name, owner_meeting=meeting, advisor_meeting=mutual,
                        source_scene=event.id, perspective=(event.tick + sum(map(ord, b.id))) % len(PERSPECTIVES))
        return None

    def add_dialogue(self, event, cue):
        if cue["kind"] == "recall":
            event.turns.append(Turn(cue["owner"], PERSPECTIVES[cue["perspective"]][1]))
            return
        name = cue["subject_name"]
        activity = cue["owner_meeting"]["activity"]
        question = f"I ran into {name} while {activity}. I'd like to see them again. How would you bring it up?"
        mutual = cue["advisor_meeting"]
        answer = PERSPECTIVES[cue["perspective"]][0]
        if mutual:
            answer = f"I've met {name} too, {mutual['activity']}. " + answer
        event.turns.extend([Turn(cue["owner"], question), Turn(cue["advisor"], answer)])
        cue["quote"] = answer

    def remember(self, event, cue):
        if cue and cue["kind"] == "advice":
            self.advice[cue["owner"], cue["subject"]] = {
                k: cue[k] for k in ("owner", "advisor", "subject", "source_scene", "quote", "perspective")}
        activity = PUBLIC_ACTIVITIES.get(event.venue_id)
        if activity and len(event.participants) == 2:
            a, b = event.participants
            for owner, other in ((a, b), (b, a)):
                meetings = self.met[owner]
                meetings.pop(other, None)
                meetings[other] = dict(scene=event.id, tick=event.tick, activity=activity)
