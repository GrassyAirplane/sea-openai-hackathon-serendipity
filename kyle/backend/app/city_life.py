"""Authored social scenes for synthetic residents, grounded in the current activity."""

from datetime import date, timedelta
from itertools import combinations

from .schemas import Turn
from . import stub

START = date(2027, 1, 1)

# The invitation, reply and follow-through belong to the same physical scene.
SCENES = {
    "court": [
        ("Want the back court? My serve keeps landing halfway up the net.", "I'll take the back. Give it a little more height and I'll chase the return.", "Deal. If this goes over, that's already a personal best."),
        ("One more doubles game before our booking ends?", "Yes, but swap partners. I've been aiming at the same poor person all evening.", "Fair. Switch sides while I find a shuttle that still has feathers.")],
    "gym": [
        ("Are you using this bench for another set?", "One more. Want to work in? I'll move the weights.", "That works. Let me wipe it down when you finish."),
        ("Can you watch my last rep? I keep rushing the way down.", "Sure. I'll count three on the way down. Tell me if I'm too slow.", "Three felt much better. Your turn?")],
    "trail": [
        ("Hold on a second. Hear that tapping above the trail?", "There, on the pale trunk. I would have walked straight past it.", "Let's let the faster group through. I want another look."),
        ("The short loop forks here. How are your legs?", "Fine, but I've got half a bottle left. Short loop and breakfast?", "Short loop it is. I'll take the muddy side.")],
    "food": [
        ("They've brought one more plate than we ordered. Shall we share it?", "Yes, slide it over. I'll grab another spoon before the gravy disappears.", "Here. Take the crispy bit while it's still hot."),
        ("That smells good. Did you order off the board or just point?", "I asked what they'd just cooked. Hasn't let me down yet.", "I'm borrowing that line when the server comes back."),
        ("Can I squeeze in here? The lunch queue's reached the door.", "Of course. I'll move my bag. Have you already ordered?", "Just did. Shout if yours comes first and I'll collect both.")],
    "work": [
        ("Can I borrow your eyes for a minute? I've looked at this so long everything looks the same.", "Show me the two versions without telling me which one you prefer.", "Good idea. I nearly gave it away with my face."),
        ("Is that the last free socket? My battery's on two percent.", "Take it. I'm on paper for the next half hour anyway.", "Lifesaver. I'll bring you a coffee when I go downstairs.")],
    "music": [
        ("Did you catch what the bass player did before the chorus?", "The little pause? I thought we'd lost a beat until everyone came back together.", "Exactly. I hope they play that one again."),
        ("Want the seat closer to the stage? I'm happy standing here.", "I'll take it for this tune, then we swap. The view's too good to keep.", "Done. I'll wave when I see the keyboard player start a solo.")],
    "books": [
        ("I nearly bought this twice. Someone changed the cover.", "Check the first page. Would you recognise it from the opening line?", "Oh, immediately. Good save. That's my lunch money back."),
        ("Whoever had this copy before us left a bus ticket inside.", "Leave it there. It makes a much better bookmark than a receipt.", "Agreed. Now I want to know where they got off.")],
    "errand": [
        ("Would you split this with me? The small packs are all gone.", "Gladly. I never get through a whole one on my own.", "Perfect. You pick the better half."),
        ("Mind holding my place while I go back for the thing I actually came for?", "Go on. I'll wave if the queue suddenly starts moving.", "Thank you. Every single time I shop without a list.")],
    "park": [
        ("Another lap, or shall we claim that bench before someone else does?", "Bench first. I want to catch the breeze while it's here.", "Good call. We can do the last lap on the way out."),
        ("Slow down a second. The light on the water's changed.", "Oh, look at that. All the towers have gone wobbly in the reflection.", "Makes getting up early feel like less of a mistake.")],
}
CONTEXT={"kopi":"food","mamak":"food","alor":"food","noodles":"food","suria":"food","pavilion":"food",
         "office":"work","studio":"work","market":"work","clinic":"work","grocer":"errand"}


OUTINGS = {
    "trail": ("take the short forest loop", "get out on the trail before breakfast"),
    "court": ("book a doubles court", "play a couple of games of badminton"),
    "park": ("do a slow lap around the lake", "run in the park before it gets hot"),
    "books": ("browse the paperback swap", "lose an hour in the bookshop"),
    "market": ("look around the print stalls", "see what the printmakers have brought in"),
    "grocer": ("choose something at the market and cook it together", "pick up ingredients and try a new recipe"),
    "music": ("catch an early jazz set", "catch a band before the last train"),
    "studio": ("drop by the open studio", "spend the afternoon making something at the studio"),
}


def calendar_day(day):
    return START + timedelta(days=day-1)


def conversation(group, venue, tick, index, lives, previous, rng, blocks, city):
    # Only existing eligible, directly conversing pairs receive observations.
    event = stub.converse(group, venue, tick, index)
    a,b = group[:2]
    pair=tuple(sorted((a.id,b.id)))
    prior=previous.get(pair)
    speaker=rng.choice(group[:2])
    listener=b if speaker==a else a
    context=CONTEXT.get(venue,venue)
    opening,reply,closing=rng.choice(SCENES.get(context,SCENES["work"]))
    turns=[Turn(a.id,opening),Turn(b.id,reply),Turn(a.id,closing)]
    if prior and tick-prior[1]<35 and prior[0]!=venue and rng.random()<.45:
        turns.insert(0,Turn(a.id,f"Hey, {b.name}! Last time I saw you was at {blocks[prior[0]]['label']}." ))
    life=lives[speaker.id]
    story_memory = None
    strength, reason = .65, "Both agents responded to a shared activity."
    evidence = [turns.index(next(t for t in turns if t.text == opening)),
                turns.index(next(t for t in turns if t.text == reply))]
    if prior and prior[2] and tick-prior[1] <= 60 and rng.random()<.8:
        owner,topic = prior[2]
        speaker = a if a.id==owner else b
        listener = b if speaker==a else a
        question,answer=lives[owner]["followups"][topic]
        strength, reason = .95, "One agent remembered a previous story and the other continued it."
        evidence = [len(turns),len(turns)+1]
        turns.extend([Turn(listener.id,question),Turn(speaker.id,answer)])
    elif rng.random()<.60:
        topic=rng.randrange(len(life["stories"]))
        story=life["stories"][topic]
        strength, reason = .82, "A specific question about a personal story received a direct answer."
        evidence = [len(turns)+1,len(turns)+2]
        turns.extend([Turn(speaker.id,story[0]),Turn(listener.id,story[1]),Turn(speaker.id,story[2])])
        story_memory=(speaker.id,topic)
    elif rng.random()<.4:
        turns.append(Turn(speaker.id,life["voice"]))
    if rng.random() < .28:
        # A concrete proposal tests whether these authored routines fit together.
        activity = rng.choice(lives[a.id]["days_off"])
        invite = OUTINGS.get(activity, ("visit "+blocks[activity]["label"], ""))[0]
        preferences = lives[b.id]["days_off"] + lives[b.id]["evenings"]
        evidence = [len(turns), len(turns)+1]
        plan = city.available_outing(a, b, activity, tick)
        if plan:
            when = calendar_day(plan["day"]).strftime("%a %d %b")
            together = " for a date" if plan["kind"] == "Date" else " together"
            turns.append(Turn(a.id, f"Want to {invite}{together} on {when} at {plan['time']}?"))
        else:
            turns.append(Turn(a.id, f"Want to {invite} sometime?"))
        if activity in preferences:
            reply = "Yes, I'll meet you there." if plan else "Sounds good. Let's find a time later."
            turns.append(Turn(b.id, reply))
            if plan:
                city.book_outing(plan, event.id, turns[-2:])
            strength, reason = .92, "Both agents expressed interest in the suggested outing."
        else:
            alt_id = lives[b.id]["days_off"][0]
            alternate = OUTINGS.get(alt_id, ("", "visit "+blocks[alt_id]["label"]))[1]
            turns.append(Turn(b.id, f"I'd probably pass on that one. When I get a free afternoon I like to {alternate}."))
            strength, reason = .27, "Their preferred ways to spend a day off differed on this outing."
    for signal in event.affinity:
        if {signal.source,signal.target} == set(pair):
            signal.score = round(.30 * signal.score + .70 * strength, 4)
            signal.reason,signal.evidence_turns = reason,evidence
    for other in group[2:]:
        invite,answer=rng.choice([
            ("There's room here if you'd like to join us.", "Thanks. I thought you were keeping that spot for somebody."),
            ("Good timing. Pull up next to us?", "Give me a second to put this bag down. It's been a long morning."),
            ("Come over. Have you two met before?", "I recognise the face. I'm "+other.name+", by the way.")])
        for signal in event.affinity:
            if {signal.source,signal.target} == {a.id,other.id}:
                signal.score=round(.30*signal.score + .70*.48,4)
                signal.reason="A brief group introduction provided limited one-to-one evidence."
                signal.evidence_turns=[len(turns),len(turns)+1]
        turns.extend([Turn(a.id,other.name+"! "+invite),Turn(other.id,answer)])
    for x,y in combinations(group,2):
        ids=tuple(sorted((x.id,y.id)))
        previous[ids]=(venue,tick,story_memory if ids==pair else None)
    event.turns=turns
    return event
