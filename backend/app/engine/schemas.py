"""Shared records for the city simulation."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Persona:
    id: str
    name: str
    is_real_user: bool
    age: int
    gender: str
    seeking: List[str]
    bio: str
    values: List[str]
    interests: List[str]
    humour: str
    conversation_style: str
    deal_breakers: List[str]
    daily_rhythm: str
    answers: Dict[str, str]
    consent_share: List[str]
    feedback_notes: List[str]
    relationship_goal: str = ""
    matching_opt_in: bool = False
    interview_preferences: List[str] = field(default_factory=list)


@dataclass
class Venue:
    id: str
    name: str
    capacity: int
    hours: List[str]
    interests: List[str]


@dataclass
class AgentState:
    persona_id: str
    location: str = "home"
    memory: List[str] = field(default_factory=list)


@dataclass
class Action:
    go_to: str
    second_choice: str
    approach: Optional[str] = None


@dataclass
class Turn:
    speaker: str
    text: str


@dataclass
class Affinity:
    source: str
    target: str
    score: float
    reason: str
    evidence_turns: List[int] = field(default_factory=list)


@dataclass
class Encounter:
    id: str
    tick: int
    venue_id: str
    participants: List[str]
    turns: List[Turn]
    affinity: List[Affinity]


@dataclass
class Edge:
    source: str
    target: str
    encounters: int = 0
    mean_affinity: float = 0.0

    encounter_ids: List[str] = field(default_factory=list)

    def observe(self, score: float, encounter_id: str) -> None:
        if encounter_id in self.encounter_ids:
            return
        self.encounter_ids.append(encounter_id)
        self.encounters += 1
        self.mean_affinity += (score - self.mean_affinity) / self.encounters


@dataclass
class Match:
    participants: List[str]
    mutual: float
    explanation: str
    quotes: List[Turn]
    date_plan: str


@dataclass
class Feedback:
    persona_id: str
    match_id: str
    rating: int
    notes: str
    approved: bool
