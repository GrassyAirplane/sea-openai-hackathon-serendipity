"""A complete KL season with bounded, concurrent GPT dialogue on selected encounters."""

import argparse
import asyncio
from collections import Counter
from dataclasses import asdict
import json
from time import monotonic
from uuid import uuid4

from .city_life import calendar_day
from .codex_model import CodexModel
from .kl_city import KLCity
from .llm import ModelError, ResponsesModel
from .profiles import load_personas
from .run_logs import RUN_TYPES, run_path
from .schemas import Affinity, Turn
from .season import SCHEDULE, simulate
from .social import PERSPECTIVES
from .worldbox import DATA, compatible

MAX_SCENES = 50
PARALLEL_REQUESTS = 4
INSTRUCTION = (
    "Write the entire simulated conversation, starting with the opening line. Return six short spoken "
    "lines in the supplied speaker_order, without labels or stage directions. Use the residents' "
    "public profiles, activity, venue and previous meeting facts. Let each speaker react to what "
    "was just said. Allow everyday politeness, silence about romance and genuine disagreement. "
    "For friend_advice, A opens by naming the subject and asking for perspective. B gives advice in "
    "line two. B may mention their own supplied firsthand meeting. Never claim to know an absent "
    "person's feelings. For remembered_advice, only its owner heard it. Let it inform a question "
    "they ask in their own words. Assess only the pair's direct reactions. "
    "If a booking is supplied, use the final two lines for A to suggest and B to accept that specific "
    "outing. Otherwise do not invent bookings. If assess_pair is true and the exchange provides concrete "
    "romantic evidence between A and B (including disinterest), score each direction from 0 to 1, cite "
    "one zero-based line index from each of A and B and explain why. Otherwise set evidence to false."
)
FIELDS = dict(lines={"type": "array", "items": {"type": "string"}}, evidence={"type": "boolean"},
              score_a={"type": "number"}, score_b={"type": "number"},
              cite_a={"type": "integer"}, cite_b={"type": "integer"}, reason={"type": "string"})


def public_profile(person):
    if person.is_real_user:
        return {k: getattr(person, k) for k in person.consent_share}
    return dict(style=person.conversation_style, bio=person.bio, interests=person.interests,
                values=person.values, humour=person.humour)


def select_scenes(people, seed, days, count, *, all_encounters=False):
    city = KLCity(seed, people=people)
    city.end_tick = days * len(SCHEDULE)
    profiles = {p.id: p for p in people}
    previous, chosen = {}, {}
    for day in range(1, days + 1):
        city.daily_meetings = dict.fromkeys(city.daily_meetings, 0)
        for hour in SCHEDULE:
            tick = city.advance(city.tick + 1, hour, compact=True, day=day)
            bucket = (tick["tick"] - 1) * count // city.end_tick
            for event in tick["encounters"]:
                ids = event["participants"]
                a, b = (profiles[pid] for pid in ids[:2])
                assess = compatible(a, b) and not (a.deal_breakers or b.deal_breakers)
                cue = event.get("social_context")
                advice = cue and cue["kind"] == "advice"
                friend_slot = bucket % 4 == 1
                if not all_encounters and (len(ids) != 2 or not (assess or (advice and friend_slot))):
                    continue
                pair = tuple(sorted(ids[:2]))
                last = previous.get(pair)
                block = city.blocks[event["venue_id"]]
                booked = any(set(p["participants"]) == set(ids) for p in city.current_bookings)
                invitation = next((p for p in tick["calendar_updates"] if p["source_id"] == event["id"]), None)
                kind = "date" if booked else "invitation" if invitation else "repeat" if last else "first"
                priority = int(kind == ("first", "repeat", "invitation", "date")[bucket % 4])
                if friend_slot and advice:
                    priority = 2
                key = event["id"] if all_encounters else bucket
                if key not in chosen or priority > chosen[key][0]:
                    if all_encounters and len(chosen) >= count:
                        raise ValueError(f"All-dialogue run exceeds the {count}-scene limit. Choose fewer days "
                                         "or raise --max-scenes (up to 50). No model requests were sent.")
                    context = dict(day=day, time=hour, venue=block["label"], occasion=kind,
                                   previous_meeting=last, assess_pair=assess,
                                   speaker_order=list("ABABAB" if len(ids) == 2 else "ABCCAB"),
                                   booking=dict(date=str(calendar_day(invitation["day"])), time=invitation["time"],
                                                venue=city.blocks[invitation["venue"]]["label"]) if invitation else None)
                    for label, pid in zip("ABC", ids):
                        context[label] = public_profile(profiles[pid])
                        context[label]["activity"] = city.activity_at(pid, block["id"], day, hour)
                    if advice:
                        context["friend_advice"] = dict(subject=cue["subject_name"],
                            A_met_while=cue["owner_meeting"]["activity"],
                            B_met_while=cue["advisor_meeting"]["activity"] if cue["advisor_meeting"] else None,
                            suggested_approach=PERSPECTIVES[cue["perspective"]][0])
                    elif cue:
                        context["remembered_advice"] = dict(owner="ABC"[ids.index(cue["owner"])],
                            advisor=profiles[cue["advisor"]].name, quote=cue["quote"], source_scene=cue["source_scene"])
                    chosen[key] = (priority, event["id"], context)
                previous[pair] = dict(day=day, venue=block["label"])
    return {scene: context for _, scene, context in chosen.values()}


def valid_dialogue(reply, speaker_order):
    lines = reply["lines"]
    if (not isinstance(lines, list) or len(lines) != 6 or
            any(not isinstance(line, str) or not 0 < len(line.strip()) <= 300 for line in lines)):
        return False
    if type(reply["evidence"]) is not bool:
        return False
    if not reply["evidence"]:
        return True
    return (all(type(reply[k]) in (int, float) and 0 <= reply[k] <= 1 for k in ("score_a", "score_b"))
            and type(reply["cite_a"]) is int and 0 <= reply["cite_a"] < 6
            and speaker_order[reply["cite_a"]] == "A"
            and type(reply["cite_b"]) is int and 0 <= reply["cite_b"] < 6
            and speaker_order[reply["cite_b"]] == "B"
            and isinstance(reply["reason"], str) and 0 < len(reply["reason"].strip()) <= 500)


async def enrich(model, scenes, deadline):
    extensions, failures = {}, Counter()
    semaphore = asyncio.Semaphore(getattr(model, "concurrency", PARALLEL_REQUESTS))
    unavailable = False

    tasks_by_scene = {}

    async def generate(scene, context):
        nonlocal unavailable
        memory = context.get("remembered_advice")
        if memory and memory["source_scene"] in scenes:
            # The next encounter must hear the advice that actually made it into the replay.
            source = memory["source_scene"]
            await tasks_by_scene[source]
            if source in extensions:
                context = dict(context, remembered_advice=dict(memory, quote=extensions[source]["lines"][1].strip()))
        async with semaphore:
            if unavailable or monotonic() >= deadline:
                return
            try:
                reply = await model.ask_async("encounter", INSTRUCTION, context, FIELDS)
                valid = valid_dialogue(reply, context["speaker_order"])
                if valid and "friend_advice" in context:
                    valid = context["friend_advice"]["subject"].casefold() in reply["lines"][0].casefold()
                if valid:
                    extensions[scene] = reply
                else:
                    failures["invalid scene"] += 1
            except ModelError as exc:
                failures[str(exc)] += 1
                if exc.status in (401, 403, 429, 503):
                    unavailable = True

    # Visit early and late windows in alternating order if the provider slows down.
    items = list(scenes.items())
    for offset in range(4):
        for scene, context in items[offset::4]:
            tasks_by_scene[scene] = asyncio.create_task(generate(scene, context))
    tasks = list(tasks_by_scene.values())
    if tasks:
        _, pending = await asyncio.wait(tasks, timeout=max(0, deadline - monotonic()))
        for task in pending:
            task.cancel()
        await _join_cancelled(tasks)
    return extensions, dict(failures)


async def _join_cancelled(tasks):
    for outcome in await asyncio.gather(*tasks, return_exceptions=True):
        if isinstance(outcome, BaseException) and not isinstance(outcome, asyncio.CancelledError):
            raise outcome


class HybridCity(KLCity):
    def apply_generated_dialogue(self, event, cue):
        reply = self.extensions.get(event.id)
        if reply is None:
            return
        a, b = event.participants[:2]
        order = self.scene_contexts[event.id]["speaker_order"]
        speakers = dict(zip("ABC", event.participants))
        event.turns = [Turn(speakers[label], line.strip()) for label, line in zip(order, reply["lines"])]
        if cue and cue["kind"] == "advice":
            cue["quote"] = event.turns[1].text
        event.affinity = []
        if self.scene_contexts[event.id]["assess_pair"] and reply["evidence"]:
            cites = [reply["cite_a"], reply["cite_b"]]
            event.affinity = [Affinity(a, b, reply["score_a"], reply["reason"], cites),
                              Affinity(b, a, reply["score_b"], reply["reason"], cites)]
        for booking in self.new_bookings:
            if booking["source_id"] == event.id:
                booking["quotes"] = [asdict(turn) for turn in event.turns[-2:]]

    def advance(self, *args, **kwargs):
        tick = super().advance(*args, **kwargs)
        tick["agent_mode"] = "hybrid"
        for event in tick["encounters"]:
            if event["id"] in self.extensions:
                event["gpt_from_turn"] = 0
        return tick


def run_year(people, directory, *, days=365, run_type="test", seed=42, max_scenes=MAX_SCENES,
             model_factory=ResponsesModel, all_encounters=False):
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError("Choose 1 to 365 hybrid simulation days")
    if type(max_scenes) is not int or not 0 <= max_scenes <= MAX_SCENES:
        raise ValueError("Choose 0 to 50 GPT scenes")
    using_codex = model_factory is CodexModel
    if using_codex and any(p.is_real_user for p in people):
        raise ValueError("Local Codex runs support synthetic profiles only")
    world = HybridCity(seed, people=people)
    count = min(max_scenes, world.budget.limit)
    world.end_tick = days * len(SCHEDULE)
    world.extensions = {}
    scenes, failures = {}, {}
    model = None
    try:
        if all_encounters:
            scenes = select_scenes(people, seed, days, count, all_encounters=True)
        if count:
            try:
                model = model_factory(world.budget)
            except ModelError as exc:
                failures[str(exc)] = 1
        if model:
            world.model = model
            if not all_encounters:
                scenes = select_scenes(people, seed, days, count)
            planning_seconds = monotonic() - world.budget.started
            # Reserve at least 35 seconds for the authoritative replay, journals and final graph.
            cutoff = world.budget.deadline - max(35, 2 * planning_seconds)
            world.extensions, failures = model.loop.run_until_complete(enrich(model, scenes, cutoff))
        if all_encounters and len(world.extensions) != len(scenes):
            raise ModelError(f"Generated {len(world.extensions)} of {len(scenes)} required conversations. "
                             f"Run incomplete. {failures or 'Generation deadline reached.'}")
        world.scene_contexts = scenes
        world.hybrid_stats = dict(dialogue_mode="all" if all_encounters else "sampled",
                                  selected=len(scenes), gpt_scenes=len(world.extensions),
                                  fallback_scenes=len(scenes) - len(world.extensions), provider_issues=failures)
        if using_codex:
            world.hybrid_stats.update(provider="codex", billing="chatgpt_plan", scene_limit=count,
                                      budget_usd=None, known_cost_usd=None, reserved_or_used_usd=None)
        else:
            world.hybrid_stats.update(known_cost_usd=round(world.budget.known_usd, 6),
                                      reserved_or_used_usd=round(world.budget.committed_usd, 6))
        result = simulate(world, directory, days, engine="hybrid", run_type=run_type)
    finally:
        if model:
            model.close()
    return dict(result, **world.hybrid_stats, engine="hybrid", run_id=directory.name, run_type=run_type,
                runtime_seconds=round(monotonic() - world.budget.started, 3),
                matches=world.graph.shortlist(world.people)["matches"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--dialogue", choices=("sampled", "all"), default="sampled",
                        help="Require generated dialogue for every encounter, including group conversations")
    parser.add_argument("--provider", choices=("api", "codex"), default="api")
    parser.add_argument("--max-scenes", type=int, help="Defaults to 1 for Codex and 50 for API")
    parser.add_argument("--run-type", choices=RUN_TYPES, default="test")
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()
    directory = run_path(args.run_type, args.run_id or uuid4().hex)
    limit = args.max_scenes if args.max_scenes is not None else (1 if args.provider == "codex" else MAX_SCENES)
    try:
        result = run_year(load_personas(DATA / "fixtures/npcs.json"), directory, days=args.days,
                          run_type=args.run_type, max_scenes=limit,
                          model_factory=CodexModel if args.provider == "codex" else ResponsesModel,
                          all_encounters=args.dialogue == "all")
    except (ValueError, ModelError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("checkpoints", "matches")}, indent=2))


if __name__ == "__main__":
    main()
